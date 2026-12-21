"""acg CLI."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .export import export_tracebench_need_graph, write_bundle
from .ingest import ingest_jsonl
from .models import SCHEMA_VERSION
from .query import traverse
from .store import GraphStore


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="acg", description="Agent Context Graph CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    init_p = sub.add_parser("init", help="create database schema")
    init_p.add_argument("--namespace", default="default")
    init_p.add_argument("db", type=Path)

    ingest_p = sub.add_parser("ingest", help="ingest JSONL nodes/edges")
    ingest_p.add_argument("--db", type=Path, required=True)
    ingest_p.add_argument("--namespace", required=True)
    ingest_p.add_argument("path", type=Path)

    trav_p = sub.add_parser("traverse", help="BFS traverse from a node")
    trav_p.add_argument("--db", type=Path, required=True)
    trav_p.add_argument("--namespace", required=True)
    trav_p.add_argument("--from", dest="start", required=True)
    trav_p.add_argument("--depth", type=int, default=2)
    trav_p.add_argument("--rel-type", action="append", dest="rel_types")

    search_p = sub.add_parser("search", help="keyword search nodes")
    search_p.add_argument("--db", type=Path, required=True)
    search_p.add_argument("--namespace", required=True)
    search_p.add_argument("--query", required=True)
    search_p.add_argument("--kind", default=None)

    bundle_p = sub.add_parser("export-bundle", help="write portable JSONL bundle")
    bundle_p.add_argument("--db", type=Path, required=True)
    bundle_p.add_argument("--namespace", required=True)
    bundle_p.add_argument("--out", type=Path, required=True)

    tb_p = sub.add_parser("export-tracebench", help="emit need-graph JSON for TraceBench")
    tb_p.add_argument("--db", type=Path, required=True)
    tb_p.add_argument("--namespace", required=True)
    tb_p.add_argument("--benchmark-id", required=True)
    tb_p.add_argument("--case-id", required=True)
    tb_p.add_argument("--from", dest="start", required=True)
    tb_p.add_argument("--evidence", action="append", required=True)
    tb_p.add_argument("--out", type=Path, required=True)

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
        store = GraphStore(args.db)
        store.init_schema()
        if args.command == "ingest":
            counts = ingest_jsonl(store, args.path, namespace=args.namespace)
            print(json.dumps({"status": "ok", **counts}, sort_keys=True))
            return 0
        if args.command == "traverse":
            payload = traverse(
                store,
                namespace=args.namespace,
                start_id=args.start,
                max_depth=args.depth,
                rel_types=args.rel_types,
            )
            print(json.dumps(payload, indent=2, sort_keys=True))
            return 0
        if args.command == "search":
            hits = store.search_keyword(args.namespace, args.query, kind=args.kind)
            print(json.dumps({
                "schema_version": SCHEMA_VERSION,
                "hits": hits,
            }, indent=2, sort_keys=True))
            return 0
        if args.command == "export-bundle":
            write_bundle(store, args.namespace, args.out)
            print(json.dumps({"status": "ok", "out": str(args.out)}))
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