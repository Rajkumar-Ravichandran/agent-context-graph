from __future__ import annotations

import json
from pathlib import Path

from acg.bench import run_all_fixtures_bench, run_sketch_bench

ROOT = Path(__file__).resolve().parents[1]


def test_bench_matches_published_metrics() -> None:
    published = json.loads((ROOT / "data/benchmarks/published_metrics.json").read_text(encoding="utf-8"))
    live_all = run_all_fixtures_bench()
    for fixture_id, expected in published["fixtures"].items():
        metrics = live_all["fixtures"][fixture_id]
        assert metrics["recall_at_gold"] == expected["recall_at_gold"], fixture_id
        assert metrics["gold_count"] == expected["gold_count"], fixture_id
        assert metrics["node_count"] == expected["node_count"], fixture_id
    sketch_emb = run_sketch_bench()["with_embedding"]
    expected_emb = published["sketch_with_embedding"]
    assert sketch_emb["recall_at_gold"] == expected_emb["recall_at_gold"]
    assert sketch_emb["use_embedding"] is True