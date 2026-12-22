from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _run_cli_json() -> dict:
    proc = subprocess.run(
        [sys.executable, "-m", "acg.cli", "recall-report", "--format", "json"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        env={**__import__("os").environ, "PYTHONPATH": str(ROOT / "src")},
        check=True,
    )
    return json.loads(proc.stdout)


def test_cli_recall_report_json_matches_eval_script() -> None:
    cli_payload = _run_cli_json()
    eval_proc = subprocess.run(
        [sys.executable, str(ROOT / "eval" / "publish_recall_report.py"), "--format", "json"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    eval_payload = json.loads(eval_proc.stdout)
    assert cli_payload["status"] == "ok"
    assert eval_payload["status"] == "ok"
    assert cli_payload["default_fixture_count"] == eval_payload["default_fixture_count"]
    assert cli_payload["below_baseline_floor"] == eval_payload["below_baseline_floor"]
    assert set(cli_payload["tiers"]) == set(eval_payload["tiers"])


def test_cli_recall_report_check_exit_zero() -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "acg.cli", "recall-report", "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        env={**__import__("os").environ, "PYTHONPATH": str(ROOT / "src")},
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["recall_ok"] is True
    assert not payload["below_baseline_floor"]


def test_mcp_recall_check_tool_present() -> None:
    assert "contextgraph_recall_check" in (ROOT / "src" / "acg" / "mcp_server.py").read_text(
        encoding="utf-8"
    )