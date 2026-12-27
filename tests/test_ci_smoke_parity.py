from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CI_SMOKE = ROOT / "scripts" / "ci_smoke.sh"


def test_ci_smoke_runs_default_and_props_bench_gates() -> None:
    text = CI_SMOKE.read_text(encoding="utf-8")
    assert "eval/check_published_metrics_files.py" in text
    assert "eval/check_manifest_fixtures_validate.py" in text
    assert "acg bench" in text
    assert re.search(r"check_bench_report\.py[^\n]+/tmp/acg-bench-smoke\.json", text)
    assert "acg bench --include-props-embedding" in text
    assert "--include-props-embedding" in text


_PHASE_F_EVAL_GATES = (
    "eval/check_published_recall_report.py",
    "eval/check_packaged_published_benchmarks.py",
    "eval/check_policy_ladder_presets.py",
    "eval/check_release_policy.py",
)


def test_local_smoke_runs_phase_f_eval_gates() -> None:
    smoke = CI_SMOKE.read_text(encoding="utf-8")
    for gate in _PHASE_F_EVAL_GATES:
        assert gate in smoke, gate


def test_local_smoke_runs_recall_cli_check() -> None:
    smoke = CI_SMOKE.read_text(encoding="utf-8")
    assert "acg recall-report --check" in smoke
