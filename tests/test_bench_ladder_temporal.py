from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_check_manifest_policy_temporal_py_exits_ok() -> None:
    proc = subprocess.run(
        [sys.executable, str(ROOT / "eval" / "check_manifest_policy_temporal.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["status"] == "ok"
    assert payload["policy_fixtures_checked"] >= 20