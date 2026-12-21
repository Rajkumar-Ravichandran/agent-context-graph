"""Portable discover summary JSON for TraceBench acg-discover-import."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .bench import sketch_recall_metrics
from .export import export_tracebench_need_graph
from .ingest import ingest_jsonl
from .store import GraphStore


def build_portable_discover_summary(
    store: GraphStore,
    *,
    namespace: str = "demo",
    run_id: str = "acg-portable-sketch-v1",
) -> dict[str, Any]:
    fts = sketch_recall_metrics(store, use_embedding=False)
    emb = sketch_recall_metrics(store, use_embedding=True)
    need = export_tracebench_need_graph(
        store,
        namespace=namespace,
        benchmark_id="acg-agent-context-v1",
        case_id="auth-middleware-blast",
        start_id="function:auth-middleware",
        required_evidence=["service:checkout-api", "team:payments"],
    )
    node_ids = {n["id"] for n in need["need_graph"]["nodes"]}
    evidence_ok = all(e in node_ids for e in need["required_evidence"])
    tasks = [
        {
            "task_name": "sketch_context_recall_fts",
            "success": fts["recall_at_gold"] >= 0.66,
            "category_id": "agent-context-graph",
        },
        {
            "task_name": "sketch_context_recall_embedding",
            "success": emb["recall_at_gold"] >= 0.66,
            "category_id": "agent-context-graph",
        },
        {
            "task_name": "need_graph_required_evidence",
            "success": evidence_ok,
            "category_id": "agent-context-graph",
        },
    ]
    failed = sum(1 for t in tasks if not t["success"])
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
        "need_graph": {
            "case_id": need["case_id"],
            "required_evidence": need["required_evidence"],
            "node_ids": sorted(node_ids),
        },
    }


def summary_from_sketch_db(db: Path, *, namespace: str = "demo") -> dict[str, Any]:
    root = Path(__file__).resolve().parents[2]
    store = GraphStore(db)
    store.init_schema()
    ingest_jsonl(
        store,
        root / "examples" / "sketch" / "nodes.jsonl",
        namespace=namespace,
        strict_edges=True,
    )
    return build_portable_discover_summary(store, namespace=namespace)