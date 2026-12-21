from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_forbidden_naming_policy_clean() -> None:
    proc = subprocess.run(
        [sys.executable, str(ROOT / "eval" / "check_forbidden_naming.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout