from __future__ import annotations

import json
from pathlib import Path

from acg.bench import (
    run_all_fixtures_bench,
    run_all_fixtures_embedding_bench,
    run_sketch_bench,
)

ROOT = Path(__file__).resolve().parents[1]


def test_bench_matches_published_metrics() -> None:
    published = json.loads((ROOT / "data/benchmarks/published_metrics.json").read_text(encoding="utf-8"))
    assert published.get("schema_version") in (1, 2)
    expected: dict[str, dict] = published["fixtures"]
    live_all = run_all_fixtures_bench()
    for fixture_id, exp in expected.items():
        metrics = live_all["fixtures"][fixture_id]
        assert metrics["recall_at_gold"] == exp["recall_at_gold"], fixture_id
        assert metrics["gold_count"] == exp["gold_count"], fixture_id
        assert metrics["node_count"] == exp["node_count"], fixture_id
    sketch_emb = run_sketch_bench()["with_embedding"]
    expected_emb = published["sketch_with_embedding"]
    assert sketch_emb["recall_at_gold"] == expected_emb["recall_at_gold"]
    assert sketch_emb["use_embedding"] is True

    hybrid = published.get("fixtures_hybrid_embedding")
    if hybrid is not None:
        live_emb = run_all_fixtures_embedding_bench()
        for fixture_id, exp in hybrid.items():
            metrics = live_emb["fixtures"][fixture_id]
            assert metrics["recall_at_gold"] == exp["recall_at_gold"], f"emb:{fixture_id}"
            assert metrics["use_embedding"] is True, fixture_id