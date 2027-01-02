"""acg CLI."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .bench import run_sketch_bench
from .context import build_context, canonical_context_json
from .export import export_tracebench_need_graph, import_bundle, write_bundle
from .feedback import task_fingerprint, validate_session_id
from .ingest import ingest_jsonl
from .models import SCHEMA_VERSION
from .query import traverse
from .reflection import reflect_on_observation
from .source_flow import (
    ensure_flow_output_safe,
    scan_python_flows,
    write_flow_report,
)
from .source_scan import (
    SourceScanError,
    scan_python_sources,
    tracked_source_paths,
    write_jsonl_atomic,
)
from .source_scan_js import scan_javascript_sources
from .store import GraphStore
from .temporal import as_of_payload, history_payload
from .test_impact import build_test_impact_report
from .validate import validate_jsonl_file


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="acg", description="Agent Context Graph CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    init_p = sub.add_parser("init", help="create database schema")
    init_p.add_argument("--namespace", default="default")
    init_p.add_argument("db", type=Path)

    ingest_p = sub.add_parser("ingest", help="ingest JSONL nodes/edges")
    ingest_p.add_argument("--db", type=Path, required=True)
    ingest_p.add_argument("--namespace", required=True)
    ingest_p.add_argument("--strict-edges", action="store_true")
    ingest_p.add_argument("--dry-run", action="store_true")
    ingest_p.add_argument("--no-schema-validate", action="store_true")
    ingest_p.add_argument("path", type=Path)

    scan_python_p = sub.add_parser(
        "scan-python",
        help="extract tracked Python definitions and static relationships to JSONL",
    )
    scan_python_p.add_argument("--repo", type=Path, default=Path("."))
    scan_python_p.add_argument("--namespace", default="source")
    scan_python_p.add_argument("--out", type=Path, required=True)

    scan_js_p = sub.add_parser(
        "scan-js",
        help="extract tracked JavaScript/TypeScript modules and local imports to JSONL",
    )
    scan_js_p.add_argument("--repo", type=Path, default=Path("."))
    scan_js_p.add_argument("--namespace", default="source")
    scan_js_p.add_argument("--out", type=Path, required=True)

    test_impact_p = sub.add_parser(
        "test-impact",
        help="report likely tests for current Python and web changes using local source graphs",
    )
    test_impact_p.add_argument("--repo", type=Path, default=Path("."))
    test_impact_p.add_argument(
        "--base", required=True, help="Git commit or ref to compare with the worktree"
    )

    flow_p = sub.add_parser(
        "audit-python-flows",
        help="find configured source-to-sink flows in tracked Python code",
    )
    flow_p.add_argument("--repo", type=Path, default=Path("."))
    flow_p.add_argument("--rules", type=Path, required=True)
    flow_p.add_argument("--out", type=Path, required=True)

    val_p = sub.add_parser("validate", help="validate JSONL without writing")
    val_p.add_argument("--namespace", required=True)
    val_p.add_argument("--strict-edges", action="store_true")
    val_p.add_argument("path", type=Path)

    trav_p = sub.add_parser("traverse", help="BFS traverse from a node, optionally at a time")
    trav_p.add_argument("--db", type=Path, required=True)
    trav_p.add_argument("--namespace", required=True)
    trav_p.add_argument("--from", dest="start", required=True)
    trav_p.add_argument("--depth", type=int, default=2)
    trav_p.add_argument("--rel-type", action="append", dest="rel_types")
    trav_p.add_argument("--at-ts", default=None, help="include only node and edge states valid at this ISO timestamp")

    reflect_p = sub.add_parser(
        "reflect",
        help="report explicit supporting and contradicting evidence for a memory or knowledge node",
    )
    reflect_p.add_argument("--db", type=Path, required=True)
    reflect_p.add_argument("--namespace", required=True)
    reflect_p.add_argument("--id", dest="observation_id", required=True)
    reflect_p.add_argument("--at-ts", default=None, help="report evidence valid at this ISO timestamp")

    search_p = sub.add_parser("search", help="search nodes (FTS5)")
    search_p.add_argument("--db", type=Path, required=True)
    search_p.add_argument("--namespace", required=True)
    search_p.add_argument("--query", required=True)
    search_p.add_argument("--kind", default=None)

    ctx_p = sub.add_parser("context", help="hybrid task context (FTS + traverse)")
    ctx_p.add_argument("--db", type=Path, required=True)
    ctx_p.add_argument("--namespace", required=True)
    ctx_p.add_argument("--task", default="")
    ctx_p.add_argument("--from", dest="start", default=None)
    ctx_p.add_argument("--depth", type=int, default=2)
    ctx_p.add_argument("--rel-type", action="append", dest="rel_types")
    ctx_p.add_argument("--kind", default=None)
    ctx_p.add_argument(
        "--at-ts",
        default=None,
        help="return node and relationship states valid at this ISO timestamp",
    )
    ctx_p.add_argument("--hybrid-embedding", action="store_true")
    ctx_p.add_argument(
        "--deduplicate-exact",
        action="store_true",
        help="collapse identical isolated memory nodes in the returned context",
    )
    ctx_p.add_argument("--w-embedding", type=float, default=None)
    ctx_p.add_argument(
        "--memory-scope",
        default=None,
        help='exact JSON scope for memory nodes, for example {"domain":"payments","stage":"prod"}',
    )
    ctx_p.add_argument(
        "--max-context-bytes",
        type=int,
        default=None,
        help="maximum UTF-8 bytes in the canonical compact JSON context response",
    )
    ctx_p.add_argument(
        "--include-omitted-node-ids",
        action="store_true",
        help="include node IDs for omitted context so you can fetch full nodes later",
    )
    ctx_p.add_argument(
        "--use-feedback",
        action="store_true",
        help="rank memory nodes with task-specific local feedback",
    )

    feedback_p = sub.add_parser(
        "feedback", help="record a task-specific memory context rating"
    )
    feedback_p.add_argument("--db", type=Path, required=True)
    feedback_p.add_argument("--namespace", required=True)
    feedback_p.add_argument("--task", required=True)
    feedback_p.add_argument("--node-id", required=True)
    feedback_p.add_argument("--session-id", required=True)
    feedback_p.add_argument("--rating", choices=("helpful", "unhelpful"), required=True)

    bench_p = sub.add_parser("bench", help="run local sketch recall benchmarks")
    bench_p.add_argument("--db", type=Path, default=None)
    bench_p.add_argument(
        "--include-scale",
        action="store_true",
        help="include manifest tier=scale synthetic fixtures (hub-60/80/100/120/140/160)",
    )
    bench_p.add_argument(
        "--fts-only",
        action="store_true",
        help="skip hybrid embedding fixture pass (faster; not valid for full CI parity)",
    )
    bench_p.add_argument(
        "--include-props-embedding",
        action="store_true",
        help="include tier=props_embedding fixtures (props-supplied-v1 BYO vectors)",
    )

    budget_bench_p = sub.add_parser(
        "bench-context-budget",
        help="measure gold-evidence recall across context byte budgets",
    )
    budget_bench_p.add_argument(
        "--budgets",
        default="512,1024,2048,4096",
        help="comma-separated positive UTF-8 byte limits",
    )
    budget_bench_p.add_argument(
        "--include-scale",
        action="store_true",
        help="include manifest tier=scale synthetic fixtures",
    )

    sub.add_parser(
        "bench-temporal-memory",
        help="measure temporal lookup and context retrieval under synthetic noise",
    )

    prov_p = sub.add_parser("providers", help="list embedding providers")
    prov_p.add_argument("--json", action="store_true")

    disc_p = sub.add_parser("export-discover", help="portable summary for TraceBench import")
    disc_p.add_argument("--db", type=Path, required=True)
    disc_p.add_argument("--namespace", default="demo")
    disc_p.add_argument("--out", type=Path, required=True)
    disc_p.add_argument(
        "--portfolio",
        action="store_true",
        help="export all discover profiles (bench fixtures) into one summary",
    )
    disc_p.add_argument("--run-id", default=None, help="override run_id in summary JSON")

    hist_p = sub.add_parser("history", help="entity event + revision history")
    hist_p.add_argument("--db", type=Path, required=True)
    hist_p.add_argument("--namespace", required=True)
    hist_p.add_argument("--id", dest="entity_id", required=True)

    asof_p = sub.add_parser("as-of", help="node view at timestamp")
    asof_p.add_argument("--db", type=Path, required=True)
    asof_p.add_argument("--namespace", required=True)
    asof_p.add_argument("--id", dest="entity_id", required=True)
    asof_p.add_argument("--ts", required=True)

    bundle_p = sub.add_parser("export-bundle", help="write portable JSONL bundle")
    bundle_p.add_argument("--db", type=Path, required=True)
    bundle_p.add_argument("--namespace", required=True)
    bundle_p.add_argument("--out", type=Path, required=True)

    imp_p = sub.add_parser("import-bundle", help="restore from portable bundle")
    imp_p.add_argument("--db", type=Path, required=True)
    imp_p.add_argument("--in", dest="in_dir", type=Path, required=True)
    imp_p.add_argument("--namespace", default=None)

    tb_p = sub.add_parser("export-tracebench", help="emit need-graph JSON for TraceBench")
    tb_p.add_argument("--db", type=Path, required=True)
    tb_p.add_argument("--namespace", required=True)
    tb_p.add_argument("--benchmark-id", required=True)
    tb_p.add_argument("--case-id", required=True)
    tb_p.add_argument("--from", dest="start", required=True)
    tb_p.add_argument("--evidence", action="append", required=True)
    tb_p.add_argument("--out", type=Path, required=True)

    ng_p = sub.add_parser("need-graph", help="need-graph evidence reachability")
    ng_sub = ng_p.add_subparsers(dest="need_graph_command", required=True)
    ng_check = ng_sub.add_parser(
        "check",
        help="verify required_evidence nodes are reachable from start_id (traverse)",
    )
    ng_check.add_argument("--db", type=Path, required=True)
    ng_check.add_argument("--namespace", required=True)
    ng_check.add_argument("--start-id", required=True)
    ng_check.add_argument("--evidence", action="append", required=True)
    ng_check.add_argument("--max-depth", type=int, default=3)

    rr_p = sub.add_parser(
        "recall-report",
        help="published recall summary (default + scale + props tiers)",
    )
    rr_p.add_argument("--format", choices=("json", "markdown"), default="markdown")
    rr_p.add_argument("--metrics", type=Path, default=None, help="single published_metrics file")
    rr_p.add_argument("--all-tiers", action="store_true")
    rr_p.add_argument(
        "--out",
        type=Path,
        default=None,
        help="write markdown (default pin: data/benchmarks/RECALL_REPORT.md)",
    )
    rr_p.add_argument(
        "--check",
        action="store_true",
        help="exit 1 when any fixture is below its baselines*.json floor",
    )

    serve_p = sub.add_parser("serve", help="read-only HTTP API")
    serve_p.add_argument("--db", type=Path, required=True)
    serve_p.add_argument("--namespace", required=True)
    serve_p.add_argument("--host", default="127.0.0.1")
    serve_p.add_argument("--port", type=int, default=8791)
    serve_p.add_argument(
        "--read-token",
        default=None,
        help="optional bearer token (or set ACG_READ_TOKEN); /health stays public",
    )

    mcp_p = sub.add_parser("mcp", help="stdio MCP server")
    mcp_p.add_argument("--db", type=Path, required=True)
    mcp_p.add_argument("--namespace", required=True)

    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            store = GraphStore(args.db)
            store.init_schema()
            print(json.dumps({"status": "ok", "db": str(args.db)}))
            return 0
        if args.command == "test-impact":
            payload = build_test_impact_report(args.repo, base=args.base)
            print(json.dumps(payload, indent=2, sort_keys=True))
            return 0
        if args.command == "providers":
            from .embedding_providers import list_providers

            payload = list_providers()
            if args.json:
                print(json.dumps(payload, indent=2, sort_keys=True))
            else:
                for row in payload:
                    print(f"{row['provider_id']}: {row['description']}")
            return 0
        if args.command == "bench":
            from .bench import run_all_fixtures_bench, run_all_fixtures_embedding_bench

            if args.db is None:
                include_scale = args.include_scale
                include_props = args.include_props_embedding
                sketch = run_sketch_bench()
                if args.fts_only:
                    sketch = {"fts_graph": sketch["fts_graph"]}
                result = {
                    **sketch,
                    "all_fixtures": run_all_fixtures_bench(
                        include_scale=include_scale,
                        include_props_embedding=include_props,
                    ),
                }
                if not args.fts_only:
                    result["all_fixtures_hybrid_embedding"] = run_all_fixtures_embedding_bench(
                        include_scale=include_scale,
                        include_props_embedding=include_props,
                    )
            else:
                result = run_sketch_bench(args.db)
            print(json.dumps(result, indent=2, sort_keys=True))
            return 0
        if args.command == "bench-context-budget":
            from .bench import run_context_budget_bench

            try:
                budgets = tuple(int(part.strip()) for part in args.budgets.split(","))
            except ValueError as exc:
                raise ValueError(
                    "--budgets must be comma-separated positive integers"
                ) from exc
            result = run_context_budget_bench(
                budgets,
                include_scale=args.include_scale,
            )
            print(json.dumps(result, indent=2, sort_keys=True))
            return 0
        if args.command == "bench-temporal-memory":
            from .temporal_bench import run_temporal_memory_bench

            result = run_temporal_memory_bench()
            print(json.dumps(result, indent=2, sort_keys=True))
            return 0
        if args.command == "export-discover":
            from .discover_export import (
                build_portable_discover_summary,
                build_portfolio_discover_summary,
                seed_portfolio_fixtures,
                summary_from_portfolio_db,
            )

            if args.portfolio:
                if not args.db.exists() or args.db.stat().st_size == 0:
                    payload = summary_from_portfolio_db(
                        args.db,
                        run_id=args.run_id or "acg-portfolio-v1",
                    )
                else:
                    store = GraphStore(args.db)
                    store.init_schema()
                    seed_portfolio_fixtures(store)
                    payload = build_portfolio_discover_summary(
                        store,
                        run_id=args.run_id or "acg-portfolio-v1",
                    )
            else:
                store = GraphStore(args.db)
                store.init_schema()
                if not args.db.exists() or args.db.stat().st_size == 0 or store.get_node(
                    args.namespace, "function:auth-middleware"
                ) is None:
                    sketch = Path(__file__).resolve().parents[2] / "examples" / "sketch" / "nodes.jsonl"
                    ingest_jsonl(store, sketch, namespace=args.namespace, strict_edges=True)
                payload = build_portable_discover_summary(
                    store,
                    namespace=args.namespace,
                    run_id=args.run_id or "acg-portable-sketch-v1",
                )
            args.out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            print(json.dumps({"status": "ok", "out": str(args.out)}, sort_keys=True))
            return 0
        if args.command == "validate":
            counts = validate_jsonl_file(
                args.path,
                namespace=args.namespace,
                strict_edges=args.strict_edges,
            )
            print(json.dumps({"status": "ok", **counts}, sort_keys=True))
            return 0
        if args.command == "scan-python":
            rows, summary = scan_python_sources(args.repo, namespace=args.namespace)
            repo_root = Path(summary.pop("repo_root"))
            destination = args.out.expanduser().absolute()
            try:
                relative_output = Path(os.path.abspath(destination)).relative_to(repo_root).as_posix()
            except ValueError:
                relative_output = None
            source_paths = tracked_source_paths(repo_root)
            if relative_output in source_paths:
                raise SourceScanError("output path must not replace a tracked Python or JavaScript/TypeScript source file")
            write_jsonl_atomic(destination, rows)
            print(json.dumps({"status": "ok", "out": str(destination), **summary}, sort_keys=True))
            return 0
        if args.command == "scan-js":
            rows, summary = scan_javascript_sources(args.repo, namespace=args.namespace)
            repo_root = Path(summary.pop("repo_root"))
            destination = args.out.expanduser().absolute()
            try:
                relative_output = Path(os.path.abspath(destination)).relative_to(repo_root).as_posix()
            except ValueError:
                relative_output = None
            if relative_output in tracked_source_paths(repo_root):
                raise SourceScanError("output path must not replace a tracked Python or JavaScript/TypeScript source file")
            write_jsonl_atomic(destination, rows)
            status = "ok" if summary["analysis_status"] == "complete" else "incomplete"
            print(json.dumps({"status": status, "out": str(destination), **summary}, sort_keys=True))
            return 0 if status == "ok" else 3
        if args.command == "audit-python-flows":
            with ensure_flow_output_safe(
                args.repo, args.out, rules_path=args.rules
            ) as output_target:
                report = scan_python_flows(args.repo, args.rules)
                write_flow_report(output_target, report)
            print(json.dumps({
                "status": "ok",
                "out": str(args.out.expanduser().absolute()),
                "git_head": report["git_head"],
                "scan_state": report["scan_state"],
                "files": report["files"],
                "finding_count": report["finding_count"],
                "analysis_status": report["analysis_status"],
                "analysis_incomplete_reasons": report["analysis_incomplete_reasons"],
                "stats": report["stats"],
            }, sort_keys=True))
            return 3 if report["analysis_status"] == "incomplete" else 0
        if args.command == "recall-report":
            from .recall_report import format_report, resolve_report

            if args.check:
                from .recall_report import check_published_recall_payload

                payload = check_published_recall_payload()
                print(json.dumps(payload, indent=2, sort_keys=True))
                return 0 if payload["recall_ok"] else 1
            report, use_default_out = resolve_report(
                metrics=args.metrics,
                all_tiers=args.all_tiers,
                out=args.out,
            )
            body = format_report(
                report,
                fmt=args.format,
                out=args.out,
                use_default_out=use_default_out and args.format == "markdown",
            )
            if body is not None:
                print(body)
            return 0
        store = GraphStore(args.db)
        store.init_schema()
        if args.command == "ingest":
            counts = ingest_jsonl(
                store,
                args.path,
                namespace=args.namespace,
                strict_edges=args.strict_edges,
                dry_run=args.dry_run,
                schema_validate=not args.no_schema_validate,
            )
            print(json.dumps({"status": "ok", **counts}, sort_keys=True))
            return 0
        if args.command == "traverse":
            payload = traverse(
                store,
                namespace=args.namespace,
                start_id=args.start,
                max_depth=args.depth,
                rel_types=args.rel_types,
                at_ts=args.at_ts,
            )
            print(json.dumps(payload, indent=2, sort_keys=True))
            return 0
        if args.command == "reflect":
            payload = reflect_on_observation(
                store,
                namespace=args.namespace,
                observation_id=args.observation_id,
                at_ts=args.at_ts,
            )
            print(json.dumps(payload, indent=2, sort_keys=True))
            return 0
        if args.command == "search":
            hits = store.search_fts(args.namespace, args.query, kind=args.kind)
            print(json.dumps({
                "schema_version": SCHEMA_VERSION,
                "hits": hits,
            }, indent=2, sort_keys=True))
            return 0
        if args.command == "context":
            try:
                memory_scope = (
                    json.loads(args.memory_scope)
                    if args.memory_scope is not None
                    else None
                )
            except json.JSONDecodeError as exc:
                raise ValueError("memory_scope must be a JSON object") from exc
            payload = build_context(
                store,
                namespace=args.namespace,
                task=args.task,
                start_id=args.start,
                max_depth=args.depth,
                rel_types=args.rel_types,
                kind=args.kind,
                use_embedding=args.hybrid_embedding,
                w_embedding=args.w_embedding,
                memory_scope=memory_scope,
                max_context_bytes=args.max_context_bytes,
                include_omitted_node_ids=args.include_omitted_node_ids,
                at_ts=args.at_ts,
                deduplicate_exact=args.deduplicate_exact,
                use_feedback=args.use_feedback,
            )
            if args.max_context_bytes is None:
                print(json.dumps(payload, indent=2, sort_keys=True))
            else:
                print(canonical_context_json(payload))
            return 0
        if args.command == "feedback":
            store.record_context_feedback(
                namespace=args.namespace,
                task_key=task_fingerprint(args.task),
                node_id=args.node_id,
                session_id=validate_session_id(args.session_id),
                helpful=args.rating == "helpful",
            )
            print(json.dumps({"status": "ok", "node_id": args.node_id}))
            return 0
        if args.command == "history":
            payload = history_payload(store, args.namespace, args.entity_id)
            print(json.dumps(payload, indent=2, sort_keys=True))
            return 0
        if args.command == "as-of":
            payload = as_of_payload(store, args.namespace, args.entity_id, args.ts)
            print(json.dumps(payload, indent=2, sort_keys=True))
            return 0
        if args.command == "export-bundle":
            write_bundle(store, args.namespace, args.out)
            print(json.dumps({"status": "ok", "out": str(args.out)}))
            return 0
        if args.command == "import-bundle":
            result = import_bundle(store, args.in_dir, namespace=args.namespace)
            print(json.dumps(result, sort_keys=True))
            return 0
        if args.command == "export-tracebench":
            payload = export_tracebench_need_graph(
                store,
                namespace=args.namespace,
                benchmark_id=args.benchmark_id,
                case_id=args.case_id,
                start_id=args.start,
                required_evidence=args.evidence,
            )
            args.out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            print(json.dumps({"status": "ok", "out": str(args.out)}))
            return 0
        if args.command == "need-graph":
            from .need_graph import check_need_graph_evidence

            if args.need_graph_command != "check":
                raise ValueError(f"unknown need-graph command {args.need_graph_command!r}")
            payload = check_need_graph_evidence(
                store,
                namespace=args.namespace,
                start_id=args.start_id,
                required_evidence=list(args.evidence),
                max_depth=args.max_depth,
            )
            print(json.dumps(payload, indent=2, sort_keys=True))
            return 0 if payload["evidence_ok"] else 1
        if args.command == "serve":
            from .http_server import run_http

            run_http(
                store,
                host=args.host,
                port=args.port,
                default_namespace=args.namespace,
                read_token=args.read_token,
            )
            return 0
        if args.command == "mcp":
            from .mcp_server import run_stdio

            run_stdio(store, namespace=args.namespace)
            return 0
    except (ValueError, OSError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
