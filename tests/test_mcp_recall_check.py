from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from acg.recall_report import check_published_recall_payload

ROOT = Path(__file__).resolve().parents[1]


def test_mcp_recall_check_matches_cli_check() -> None:
    """Same JSON path as MCP contextgraph_recall_check."""
    mcp_payload = check_published_recall_payload()
    cli_proc = subprocess.run(
        [sys.executable, "-m", "acg.cli", "recall-report", "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        env={**__import__("os").environ, "PYTHONPATH": str(ROOT / "src")},
        check=True,
    )
    cli_payload = json.loads(cli_proc.stdout)
    assert mcp_payload["recall_ok"] == cli_payload["recall_ok"]
    assert mcp_payload["below_baseline_floor"] == cli_payload["below_baseline_floor"]
    assert mcp_payload["default_fixture_count"] == cli_payload["default_fixture_count"]


def test_mcp_recall_check_matches_http_semantics() -> None:
    """Lock MCP/HTTP shared helper keys (HTTP tested in test_http_recall_check)."""
    payload = check_published_recall_payload()
    for key in ("recall_ok", "below_baseline_floor", "default_fixture_count", "tiers"):
        assert key in payload