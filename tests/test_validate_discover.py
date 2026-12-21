from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACG = ROOT / ".venv" / "bin" / "acg"


def test_export_discover_passes_validator() -> None:
    tmp = Path(tempfile.mkdtemp())
    db = tmp / "d.db"
    out = tmp / "discover.json"
    acg = str(ACG) if ACG.is_file() else "acg"
    subprocess.run(
        [acg, "export-discover", "--db", str(db), "--out", str(out)],
        check=True,
        cwd=ROOT,
    )
    proc = subprocess.run(
        [sys.executable, str(ROOT / "eval/validate_discover_summary.py"), str(out)],
        capture_output=True,
        text=True,
        cwd=ROOT,
    )
    assert proc.returncode == 0, proc.stderr
    assert json.loads(proc.stdout)["status"] == "ok"