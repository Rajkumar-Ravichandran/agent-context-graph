from __future__ import annotations

import tempfile
from pathlib import Path

from acg.bench import run_fixture
from acg.synthetic_bench import SyntheticBenchSpec, generate_rows, render_jsonl

ROOT = Path(__file__).resolve().parents[1]
FIXTURE_PATH = ROOT / "examples" / "benchmark" / "synthetic-hub-40.jsonl"
SPEC = SyntheticBenchSpec(
    fixture_id="synthetic-hub-40",
    namespace="synth",
    seed=40,
    distractor_entities=30,
    distractor_knowledge=5,
)


def test_generator_is_deterministic() -> None:
    a = render_jsonl(generate_rows(SPEC))
    b = render_jsonl(generate_rows(SPEC))
    assert a == b
    assert FIXTURE_PATH.read_text(encoding="utf-8") == a


def test_synthetic_fixture_recall_gate() -> None:
    fixture = {
        "id": SPEC.fixture_id,
        "path": "examples/benchmark/synthetic-hub-40.jsonl",
        "namespace": SPEC.namespace,
        "task": SPEC.task,
        "max_depth": 2,
        "gold_ids": SPEC.gold_ids,
    }
    db = Path(tempfile.mkdtemp()) / "synth.db"
    metrics = run_fixture(fixture, db=db, use_embedding=False)
    assert metrics["recall_at_gold"] >= 0.66
    emb = run_fixture(fixture, db=Path(tempfile.mkdtemp()) / "e.db", use_embedding=True)
    assert emb["recall_at_gold"] >= 0.66