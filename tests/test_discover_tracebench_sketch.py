from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

from acg.discover_export import summary_from_sketch_db

ROOT = Path(__file__).resolve().parents[1]
GOLDEN = ROOT / "fixtures" / "tracebench" / "summary-sketch-golden.json"


def test_export_discover_matches_tracebench_sketch_golden(tmp_path: Path) -> None:
    live = summary_from_sketch_db(tmp_path / "sketch.db")
    golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
    assert live == golden


def test_validate_discover_cli_on_live_export(tmp_path: Path) -> None:
    out = tmp_path / "summary.json"
    summary = summary_from_sketch_db(tmp_path / "d.db")
    out.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    script = ROOT / "eval" / "validate_discover_summary.py"
    subprocess.run(
        [sys.executable, str(script), str(out)],
        check=True,
        cwd=ROOT,
    )


def test_tracebench_acg_discover_import_when_available(tmp_path: Path) -> None:
    if shutil.which("tracebench") is None:
        return
    out = tmp_path / "summary.json"
    summary = summary_from_sketch_db(tmp_path / "d.db")
    out.write_text(json.dumps(summary, sort_keys=True), encoding="utf-8")
    audit = tmp_path / "audit.json"
    proc = subprocess.run(
        ["tracebench", "acg-discover-import", str(out), "--json-out", str(audit)],
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(audit.read_text(encoding="utf-8"))
    assert payload.get("status") == "ok"