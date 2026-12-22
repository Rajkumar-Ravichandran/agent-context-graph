from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_check_release_policy_ok_at_cap() -> None:
    proc = subprocess.run(
        [sys.executable, str(ROOT / "eval" / "check_release_policy.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["status"] == "ok"
    assert payload["default_fixtures"] <= payload["default_cap"]