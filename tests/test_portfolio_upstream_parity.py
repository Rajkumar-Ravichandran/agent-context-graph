from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TB = ROOT.parent / "TraceBench-sequence-benchmark-current" / "examples" / "acg" / "summary-portfolio.json"
KGA = ROOT.parent / "knowledge-graph-data-agent"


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
    assert payload["expected_tasks"] == 138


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


def test_tracebench_byte_mismatch_fails(tmp_path: Path) -> None:
    golden = ROOT / "examples" / "discover" / "summary-portfolio.json"
    bad = tmp_path / "bad-summary.json"
    doc = json.loads(golden.read_text(encoding="utf-8"))
    doc["summary"]["total_tasks"] = int(doc["summary"]["total_tasks"]) + 1
    bad.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    proc = subprocess.run(
        [
            sys.executable,
            str(ROOT / "eval" / "check_portfolio_upstream.py"),
            "--tracebench-summary",
            str(bad),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 1
    assert "JSON parity" in proc.stderr or "total_tasks" in proc.stderr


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


def test_kga_sibling_builder_task_count_when_present() -> None:
    script = KGA / "eval" / "build_acg_discover_summary.py"
    if not script.is_file():
        return
    proc = subprocess.run(
        [
            sys.executable,
            str(ROOT / "eval" / "check_portfolio_upstream.py"),
            "--kga-root",
            str(KGA),
            "--require-kga",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["kga_checked"] is True
    assert payload["expected_tasks"] == 138


def test_require_kga_fails_when_root_missing(tmp_path: Path) -> None:
    proc = subprocess.run(
        [
            sys.executable,
            str(ROOT / "eval" / "check_portfolio_upstream.py"),
            "--kga-root",
            str(tmp_path / "no-kga"),
            "--require-kga",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 1
    assert "KGA" in proc.stderr