from __future__ import annotations

import json
import re
from pathlib import Path

from acg.discover_profiles import load_discover_profiles

ROOT = Path(__file__).resolve().parents[1]
BENCH_MD = ROOT / "docs" / "BENCH.md"
METRICS = ROOT / "data" / "benchmarks" / "published_metrics.json"
METRICS_PROPS = ROOT / "data" / "benchmarks" / "published_metrics_props.json"


def test_bench_md_table_matches_published_metrics_node_counts() -> None:
    published = json.loads(METRICS.read_text(encoding="utf-8"))
    text = BENCH_MD.read_text(encoding="utf-8")
    for fixture_id, exp in published["fixtures"].items():
        nc = exp["node_count"]
        gold = exp["gold_count"]
        pattern = (
            rf"\| `{re.escape(fixture_id)}` \| {gold} \| \*\*1\.0\*\* \| {nc} \|"
        )
        assert re.search(pattern, text), f"BENCH.md table row mismatch for {fixture_id!r}"


def test_bench_md_props_table_matches_published_props_metrics() -> None:
    published = json.loads(METRICS_PROPS.read_text(encoding="utf-8"))
    text = BENCH_MD.read_text(encoding="utf-8")
    for fixture_id, exp in published["fixtures"].items():
        nc = exp["node_count"]
        gold = exp["gold_count"]
        pattern = (
            rf"\| `{re.escape(fixture_id)}` \| {gold} \| \*\*1\.0\*\* \| {nc} \|"
        )
        assert re.search(pattern, text), f"BENCH.md props table row mismatch for {fixture_id!r}"


def test_bench_md_discover_section_matches_portfolio_manifest() -> None:
    profiles = load_discover_profiles()["profiles"]
    tasks = len(profiles) * 3
    text = BENCH_MD.read_text(encoding="utf-8")
    assert f"**{tasks}** tasks" in text
    assert f"**{len(profiles)}** discover profiles" in text