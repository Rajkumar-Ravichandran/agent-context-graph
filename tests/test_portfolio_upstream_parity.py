from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TB = ROOT.parent / "TraceBench-sequence-benchmark-current" / "examples" / "acg" / "summary-portfolio.json"


def test_check_portfolio_upstream_script_ok() -> None:
    proc = subprocess.run(
        [sys.executable, str(ROOT / "eval" / "check_portfolio_upstream.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["status"] == "ok"
    assert payload["expected_tasks"] == 21


def test_tracebench_sibling_summary_task_count_when_present() -> None:
    if not TB.is_file():
        return
    proc = subprocess.run(
        [
            sys.executable,
            str(ROOT / "eval" / "check_portfolio_upstream.py"),
            "--tracebench-summary",
            str(TB),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    assert json.loads(proc.stdout)["tracebench_checked"] is True


def test_require_tracebench_fails_when_summary_missing(tmp_path: Path) -> None:
    missing = tmp_path / "no-summary.json"
    proc = subprocess.run(
        [
            sys.executable,
            str(ROOT / "eval" / "check_portfolio_upstream.py"),
            "--tracebench-summary",
            str(missing),
            "--require-tracebench",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 1
    assert "TraceBench summary required" in proc.stderr