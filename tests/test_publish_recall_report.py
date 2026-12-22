from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METRICS = ROOT / "data" / "benchmarks" / "published_metrics.json"


def test_publish_recall_report_json_ok() -> None:
    proc = subprocess.run(
        [sys.executable, str(ROOT / "eval" / "publish_recall_report.py"), "--format", "json"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(proc.stdout)
    assert payload["status"] == "ok"
    assert payload["default_fixture_count"] >= 31
    assert payload["min_recall_at_gold_fts"] is not None
    assert payload["min_recall_at_gold_fts"] >= 0.66
    assert not payload["below_baseline_floor"]