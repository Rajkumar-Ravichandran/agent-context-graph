from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

from acg.discover_export import summary_from_portfolio_db

ROOT = Path(__file__).resolve().parents[1]
GOLDEN = ROOT / "examples" / "discover" / "summary-portfolio.json"


def test_portfolio_discover_matches_golden(tmp_path: Path) -> None:
    live = summary_from_portfolio_db(tmp_path / "portfolio.db", run_id="acg-portfolio-v1")
    golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
    assert live == golden
    assert live["summary"]["failed_tasks"] == 0
    assert len(live.get("fixture_need_graphs", [])) == 43
    assert live["summary"]["total_tasks"] == 129


def test_portfolio_export_cli(tmp_path: Path) -> None:
    db = tmp_path / "p.db"
    out = tmp_path / "summary.json"
    acg = ROOT / ".venv" / "bin" / "acg"
    if not acg.exists():
        acg = Path(shutil.which("acg") or "acg")
    subprocess.run(
        [str(acg), "export-discover", "--portfolio", "--db", str(db), "--out", str(out)],
        check=True,
        cwd=ROOT,
    )
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["summary"]["failed_tasks"] == 0
    subprocess.run(
        [sys.executable, str(ROOT / "eval" / "validate_discover_summary.py"), str(out)],
        check=True,
        cwd=ROOT,
    )


def test_discover_profiles_packaged_copy_matches_data() -> None:
    a = json.loads((ROOT / "data/discover/profiles.json").read_text(encoding="utf-8"))
    b = json.loads((ROOT / "src/acg/discover_profiles.json").read_text(encoding="utf-8"))
    assert a == b