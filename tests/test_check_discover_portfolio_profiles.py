from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_check_discover_portfolio_profiles_ok_on_golden() -> None:
    proc = subprocess.run(
        [sys.executable, str(ROOT / "eval" / "check_discover_portfolio_profiles.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["status"] == "ok"
    assert payload["total_tasks"] == 132
    assert payload["profiles"] == 44