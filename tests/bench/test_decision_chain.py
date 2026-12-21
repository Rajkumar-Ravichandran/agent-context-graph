from __future__ import annotations

from pathlib import Path

from acg.bench import sketch_recall_metrics
from acg.ingest import ingest_jsonl
from acg.store import GraphStore

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / "examples" / "benchmark" / "decision-chain.jsonl"


def test_decision_chain_recall(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "b.db")
    store.init_schema()
    ingest_jsonl(store, FIXTURE, namespace="bench", strict_edges=True)
    metrics = sketch_recall_metrics(
        store,
        namespace="bench",
        task="rollback oncall api gateway",
        max_depth=2,
    )
    assert metrics["recall_at_gold"] >= 0.66