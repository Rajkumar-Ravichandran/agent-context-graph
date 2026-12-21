from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_print_hub_trend_row_emits_release_tag_artifact() -> None:
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "print_hub_trend_row.py"), "smoke twist"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    row = json.loads(proc.stdout.strip())
    assert row["repo"].endswith("agent-context-graph")
    assert "/releases/tag/v" in row["artifact"]
    assert row["twist"] == "smoke twist"