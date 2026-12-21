"""Local benchmark helpers (deterministic)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .context import build_context
from .ingest import ingest_jsonl
from .store import GraphStore

SKETCH_GOLD_IDS = frozenset({
    "function:auth-middleware",
    "team:payments",
    "service:checkout-api",
})


def sketch_recall_metrics(
    store: GraphStore,
    *,
    namespace: str = "demo",
    task: str = "payments auth middleware",
    max_depth: int = 2,
    use_embedding: bool = False,
) -> dict[str, Any]:
    payload = build_context(
        store,
        namespace=namespace,
        task=task,
        max_depth=max_depth,
        use_embedding=use_embedding,
    )
    found = {row["node"]["id"] for row in payload["nodes"]}
    hit = found & SKETCH_GOLD_IDS
    recall = len(hit) / len(SKETCH_GOLD_IDS)
    return {
        "benchmark": "acg-sketch-context-recall",
        "task": task,
        "max_depth": max_depth,
        "use_embedding": use_embedding,
        "gold_count": len(SKETCH_GOLD_IDS),
        "hits": sorted(hit),
        "misses": sorted(SKETCH_GOLD_IDS - hit),
        "recall_at_gold": round(recall, 4),
        "node_count": len(payload["nodes"]),
    }


def run_sketch_bench(db: Path | None = None) -> dict[str, Any]:
    import tempfile

    path = db or Path(tempfile.mkdtemp()) / "bench.db"
    store = GraphStore(path)
    store.init_schema()
    root = Path(__file__).resolve().parents[2]
    ingest_jsonl(
        store,
        root / "examples" / "sketch" / "nodes.jsonl",
        namespace="demo",
        strict_edges=True,
    )
    base = sketch_recall_metrics(store)
    emb = sketch_recall_metrics(store, use_embedding=True)
    return {"fts_graph": base, "with_embedding": emb}