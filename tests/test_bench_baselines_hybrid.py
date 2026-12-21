from __future__ import annotations

import json
from pathlib import Path

from acg.bench import run_all_fixtures_embedding_bench

ROOT = Path(__file__).resolve().parents[1]


def _assert_meets_baselines(path: str, *, include_scale: bool, include_props_embedding: bool) -> None:
    baselines = json.loads((ROOT / "data" / "benchmarks" / path).read_text(encoding="utf-8"))
    expected: dict[str, float] = baselines["fixtures"]
    payload = run_all_fixtures_embedding_bench(
        include_scale=include_scale,
        include_props_embedding=include_props_embedding,
    )
    for fixture_id, floor in expected.items():
        metrics = payload["fixtures"][fixture_id]
        actual = metrics["recall_at_gold"]
        assert actual >= floor, f"{fixture_id} hybrid: {actual} < baseline {floor}"


def test_default_tier_hybrid_recall_meets_baselines() -> None:
    _assert_meets_baselines(
        "baselines.json",
        include_scale=False,
        include_props_embedding=False,
    )


def test_scale_tier_hybrid_recall_meets_baselines() -> None:
    _assert_meets_baselines(
        "baselines_scale.json",
        include_scale=True,
        include_props_embedding=False,
    )


def test_props_tier_hybrid_recall_meets_baselines() -> None:
    _assert_meets_baselines(
        "baselines_props.json",
        include_scale=False,
        include_props_embedding=True,
    )