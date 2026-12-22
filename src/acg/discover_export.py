"""Portable discover summary JSON for TraceBench acg-discover-import."""

from __future__ import annotations

import json
import os
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from .bench import load_manifest, sketch_recall_metrics
from .discover_profiles import fixture_for_profile, load_discover_profiles
from .export import export_tracebench_need_graph
from .need_graph import check_need_graph_evidence
from .ingest import ingest_jsonl
from .store import GraphStore


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


@contextmanager
def _embedding_provider(provider_id: str | None) -> Iterator[None]:
    if not provider_id:
        yield
        return
    old = os.environ.get("ACG_EMBEDDING_PROVIDER")
    os.environ["ACG_EMBEDDING_PROVIDER"] = provider_id
    try:
        yield
    finally:
        if old is None:
            os.environ.pop("ACG_EMBEDDING_PROVIDER", None)
        else:
            os.environ["ACG_EMBEDDING_PROVIDER"] = old


def _portfolio_namespace(profile: dict[str, Any], fixture: dict[str, Any]) -> str:
    override = profile.get("portfolio_namespace")
    if override is not None:
        if not isinstance(override, str) or not override.strip():
            raise ValueError(f"profile {profile.get('fixture_id')!r}: portfolio_namespace must be non-empty")
        return override
    return str(fixture["namespace"])


def _ingest_jsonl_renamespace(
    store: GraphStore,
    path: Path,
    *,
    namespace: str,
    strict_edges: bool,
) -> None:
    """Ingest JSONL while forcing every row namespace (bench fixtures may name a shared ns)."""
    rewritten: list[str] = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        row = json.loads(line)
        if not isinstance(row, dict):
            raise ValueError("each JSONL row must be an object")
        row = dict(row)
        row["namespace"] = namespace
        rewritten.append(json.dumps(row, ensure_ascii=False))
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".jsonl", delete=False) as tmp:
        tmp.write("\n".join(rewritten) + ("\n" if rewritten else ""))
        tmp_path = Path(tmp.name)
    try:
        ingest_jsonl(store, tmp_path, namespace=namespace, strict_edges=strict_edges)
    finally:
        tmp_path.unlink(missing_ok=True)


def seed_portfolio_fixtures(store: GraphStore) -> None:
    manifest = load_manifest()
    profiles = load_discover_profiles()
    root = _repo_root()
    seen_ingests: set[str] = set()
    for profile in profiles["profiles"]:
        fixture = fixture_for_profile(manifest, profile["fixture_id"])
        ns = _portfolio_namespace(profile, fixture)
        path_key = f"{fixture['path']}@{ns}"
        if path_key in seen_ingests:
            continue
        seen_ingests.add(path_key)
        fixture_path = root / fixture["path"]
        if profile.get("portfolio_namespace"):
            _ingest_jsonl_renamespace(store, fixture_path, namespace=ns, strict_edges=True)
        else:
            ingest_jsonl(
                store,
                fixture_path,
                namespace=ns,
                strict_edges=True,
                per_line_namespace=bool(fixture.get("multi_namespace")),
            )


def _tasks_for_profile(
    store: GraphStore,
    *,
    fixture: dict[str, Any],
    profile: dict[str, Any],
    min_recall: float,
) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    fid = fixture["id"]
    query_ns = _portfolio_namespace(profile, fixture)
    legacy = bool(profile.get("legacy_task_prefix"))
    fts_name = "sketch_context_recall_fts" if legacy else f"{fid}:context_recall_fts"
    emb_name = "sketch_context_recall_embedding" if legacy else f"{fid}:context_recall_embedding"
    need_name = "need_graph_required_evidence" if legacy else f"{fid}:need_graph_evidence"

    fts = sketch_recall_metrics(
        store,
        namespace=query_ns,
        task=fixture["task"],
        max_depth=int(fixture.get("max_depth", 2)),
        use_embedding=False,
        gold_ids=frozenset(fixture["gold_ids"]),
    )
    provider_id = fixture.get("embedding_provider")
    with _embedding_provider(str(provider_id) if provider_id else None):
        emb = sketch_recall_metrics(
            store,
            namespace=query_ns,
            task=fixture["task"],
            max_depth=int(fixture.get("max_depth", 2)),
            use_embedding=True,
            gold_ids=frozenset(fixture["gold_ids"]),
        )
    tasks: list[dict[str, Any]] = [
        {
            "task_name": fts_name,
            "success": fts["recall_at_gold"] >= min_recall,
            "category_id": "agent-context-graph",
        },
        {
            "task_name": emb_name,
            "success": emb["recall_at_gold"] >= min_recall,
            "category_id": "agent-context-graph",
        },
    ]
    need_summary: dict[str, Any] | None = None
    need_cfg = profile.get("need_graph")
    if isinstance(need_cfg, dict):
        need = export_tracebench_need_graph(
            store,
            namespace=query_ns,
            benchmark_id=need_cfg["benchmark_id"],
            case_id=need_cfg["case_id"],
            start_id=need_cfg["start_id"],
            required_evidence=list(need_cfg["required_evidence"]),
            max_depth=int(need_cfg.get("max_depth", 3)),
        )
        check = check_need_graph_evidence(
            store,
            namespace=query_ns,
            start_id=need_cfg["start_id"],
            required_evidence=list(need_cfg["required_evidence"]),
            max_depth=int(need_cfg.get("max_depth", 3)),
        )
        evidence_ok = check["evidence_ok"]
        node_ids = {n["id"] for n in need["need_graph"]["nodes"]}
        tasks.append({
            "task_name": need_name,
            "success": evidence_ok,
            "category_id": "agent-context-graph",
        })
        need_summary = {
            "fixture_id": fid,
            "case_id": need["case_id"],
            "required_evidence": need["required_evidence"],
            "node_ids": sorted(node_ids),
        }
    return tasks, need_summary


def build_portfolio_discover_summary(
    store: GraphStore,
    *,
    run_id: str = "acg-portfolio-v1",
    min_recall: float | None = None,
) -> dict[str, Any]:
    manifest = load_manifest()
    profiles_doc = load_discover_profiles()
    min_recall = float(min_recall if min_recall is not None else profiles_doc.get("min_recall_at_gold", 0.66))

    all_tasks: list[dict[str, Any]] = []
    fixture_need_graphs: list[dict[str, Any]] = []
    primary_need: dict[str, Any] | None = None

    for profile in profiles_doc["profiles"]:
        fixture = fixture_for_profile(manifest, profile["fixture_id"])
        tasks, need_summary = _tasks_for_profile(
            store, fixture=fixture, profile=profile, min_recall=min_recall
        )
        all_tasks.extend(tasks)
        if need_summary:
            fixture_need_graphs.append(need_summary)
            if primary_need is None and profile.get("legacy_task_prefix"):
                primary_need = {
                    "case_id": need_summary["case_id"],
                    "required_evidence": need_summary["required_evidence"],
                    "node_ids": need_summary["node_ids"],
                }

    failed = sum(1 for t in all_tasks if not t["success"])
    return {
        "schema_version": 1,
        "run_id": run_id,
        "graph_label": "agent-context-graph",
        "acg_verified": failed == 0,
        "summary": {
            "total_tasks": len(all_tasks),
            "failed_tasks": failed,
        },
        "task_results": all_tasks,
        "need_graph": primary_need,
        "fixture_need_graphs": fixture_need_graphs,
    }


def build_portable_discover_summary(
    store: GraphStore,
    *,
    namespace: str = "demo",
    run_id: str = "acg-portable-sketch-v1",
) -> dict[str, Any]:
    """Single-sketch summary (TraceBench examples/acg/summary-sketch.json shape)."""
    del namespace  # sketch profile namespace comes from manifest
    manifest = load_manifest()
    profiles = load_discover_profiles()
    sketch_profile = next(p for p in profiles["profiles"] if p.get("legacy_task_prefix"))
    fixture = fixture_for_profile(manifest, sketch_profile["fixture_id"])
    min_recall = float(load_discover_profiles().get("min_recall_at_gold", 0.66))
    tasks, need_summary = _tasks_for_profile(
        store, fixture=fixture, profile=sketch_profile, min_recall=min_recall
    )
    failed = sum(1 for t in tasks if not t["success"])
    need_block = None
    if need_summary:
        need_block = {
            "case_id": need_summary["case_id"],
            "required_evidence": need_summary["required_evidence"],
            "node_ids": need_summary["node_ids"],
        }
    return {
        "schema_version": 1,
        "run_id": run_id,
        "graph_label": "agent-context-graph",
        "acg_verified": True,
        "summary": {
            "total_tasks": len(tasks),
            "failed_tasks": failed,
        },
        "task_results": tasks,
        "need_graph": need_block,
    }


def summary_from_sketch_db(db: Path, *, namespace: str = "demo") -> dict[str, Any]:
    store = GraphStore(db)
    store.init_schema()
    root = _repo_root()
    ingest_jsonl(
        store,
        root / "examples" / "sketch" / "nodes.jsonl",
        namespace=namespace,
        strict_edges=True,
    )
    return build_portable_discover_summary(store, namespace=namespace)


def summary_from_portfolio_db(db: Path, *, run_id: str = "acg-portfolio-v1") -> dict[str, Any]:
    store = GraphStore(db)
    store.init_schema()
    seed_portfolio_fixtures(store)
    return build_portfolio_discover_summary(store, run_id=run_id)