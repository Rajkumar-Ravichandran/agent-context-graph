from __future__ import annotations

from pathlib import Path

from acg.bench import SKETCH_GOLD_IDS, sketch_recall_metrics
from acg.ingest import ingest_jsonl
from acg.store import GraphStore

ROOT = Path(__file__).resolve().parents[2]
SKETCH = ROOT / "examples" / "sketch" / "nodes.jsonl"


def test_context_recall_on_sketch(tmp_path: Path) -> None:
    db = tmp_path / "bench.db"
    store = GraphStore(db)
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    metrics = sketch_recall_metrics(store)
    assert metrics["recall_at_gold"] >= 0.66
    assert set(metrics["hits"]) & SKETCH_GOLD_IDS