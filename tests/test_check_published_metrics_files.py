from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_check_published_metrics_files_ok() -> None:
    proc = subprocess.run(
        [sys.executable, str(ROOT / "eval" / "check_published_metrics_files.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    out = json.loads(proc.stdout)
    assert out["status"] == "ok"
    assert out["files_checked"] == 3


def test_check_published_metrics_files_detects_bad_json(tmp_path: Path) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text("{", encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(ROOT / "eval" / "check_published_metrics_files.py"), str(bad)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 1