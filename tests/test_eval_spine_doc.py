from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVAL_SPINE = ROOT / "docs" / "EVAL_SPINE.md"


def test_eval_spine_referenced_paths_exist() -> None:
    text = EVAL_SPINE.read_text(encoding="utf-8")
    paths = set(re.findall(r"\]\(\.\./([^)]+)\)", text))
    paths.update(re.findall(r"`(eval/[^`]+)`", text))
    paths.update(re.findall(r"`(scripts/[^`]+)`", text))
    paths.add("scripts/eval_spine_checks.sh")
    # workflow path mentioned in prose only — ensure eval spine lists core gates
    required = {
        "data/benchmarks/published_metrics.json",
        "eval/check_bench_report.py",
        "eval/check_discover_portfolio_golden.py",
        "eval/check_discover_portfolio_profiles.py",
        "eval/check_portfolio_upstream.py",
        "eval/check_forbidden_naming.py",
        "eval/refresh_published_metrics.py",
        "eval/check_published_metrics_files.py",
        "eval/check_manifest_fixtures_validate.py",
        "eval/check_baselines_tiers.py",
        "eval/check_published_recall_report.py",
        "data/benchmarks/RECALL_REPORT.md",
        "scripts/phase_f_plus_acceptance.sh",
        "eval/check_packaged_published_benchmarks.py",
    }
    paths |= required
    missing: list[str] = []
    for rel in sorted(paths):
        if rel.endswith(".yml") or rel.startswith("portfolio"):
            continue
        if not (ROOT / rel).is_file():
            missing.append(rel)
    assert not missing, missing