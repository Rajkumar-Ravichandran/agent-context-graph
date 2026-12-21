from __future__ import annotations

from pathlib import Path

from acg.context import build_context
from acg.ingest import ingest_jsonl
from acg.store import GraphStore

ROOT = Path(__file__).resolve().parents[2]
SKETCH = ROOT / "examples" / "sketch" / "nodes.jsonl"

GOLD_IDS = frozenset({
    "function:auth-middleware",
    "team:payments",
    "service:checkout-api",
})


def test_context_recall_on_sketch(tmp_path: Path) -> None:
    db = tmp_path / "bench.db"
    store = GraphStore(db)
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    payload = build_context(
        store,
        namespace="demo",
        task="payments auth middleware",
        max_depth=2,
    )
    found = {row["node"]["id"] for row in payload["nodes"]}
    recall = len(found & GOLD_IDS) / len(GOLD_IDS)
    assert recall >= 0.66, f"recall {recall} found={found}"
    for row in payload["nodes"]:
        assert "combined" in row["scores"]