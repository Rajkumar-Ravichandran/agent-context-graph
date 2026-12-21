from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_check_baselines_tiers_script_ok() -> None:
    proc = subprocess.run(
        [sys.executable, str(ROOT / "eval" / "check_baselines_tiers.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr or proc.stdout