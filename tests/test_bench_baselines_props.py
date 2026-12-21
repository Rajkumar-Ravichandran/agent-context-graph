from __future__ import annotations

import json
from pathlib import Path

from acg.bench import run_all_fixtures_bench

ROOT = Path(__file__).resolve().parents[1]


def test_props_recall_meets_frozen_baselines() -> None:
    baselines = json.loads(
        (ROOT / "data/benchmarks/baselines_props.json").read_text(encoding="utf-8")
    )
    expected: dict[str, float] = baselines["fixtures"]
    payload = run_all_fixtures_bench(
        include_scale=False,
        include_props_embedding=True,
    )
    for fixture_id, floor in expected.items():
        metrics = payload["fixtures"][fixture_id]
        actual = metrics["recall_at_gold"]
        assert actual >= floor, f"{fixture_id}: {actual} < baseline {floor}"