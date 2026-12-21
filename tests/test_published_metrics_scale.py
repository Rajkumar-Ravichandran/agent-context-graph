from __future__ import annotations

import json
from pathlib import Path

from acg.bench import run_all_fixtures_bench, run_all_fixtures_embedding_bench

ROOT = Path(__file__).resolve().parents[1]
SCALE_PATH = ROOT / "data" / "benchmarks" / "published_metrics_scale.json"


def test_scale_published_metrics_matches_live_bench() -> None:
    if not SCALE_PATH.is_file():
        return
    published = json.loads(SCALE_PATH.read_text(encoding="utf-8"))
    live = run_all_fixtures_bench(include_scale=True)
    live_emb = run_all_fixtures_embedding_bench(include_scale=True)
    for fixture_id, exp in published["fixtures"].items():
        metrics = live["fixtures"][fixture_id]
        assert metrics["recall_at_gold"] == exp["recall_at_gold"], fixture_id
    for fixture_id, exp in published["fixtures_hybrid_embedding"].items():
        metrics = live_emb["fixtures"][fixture_id]
        assert metrics["recall_at_gold"] == exp["recall_at_gold"], f"emb:{fixture_id}"