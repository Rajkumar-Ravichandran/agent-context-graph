from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _acg_cmd() -> list[str]:
    bin_path = ROOT / ".venv" / "bin" / "acg"
    if bin_path.is_file():
        return [str(bin_path)]
    found = shutil.which("acg")
    if found:
        return [found]
    return [sys.executable, "-c", "from acg.cli import main; raise SystemExit(main())"]


def test_bench_fts_only_matches_published_fts_recalls(tmp_path: Path) -> None:
    proc = subprocess.run(
        [*_acg_cmd(), "bench", "--fts-only"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    report = json.loads(proc.stdout)
    assert "all_fixtures_hybrid_embedding" not in report
    assert "with_embedding" not in report
    out = tmp_path / "bench-fts.json"
    out.write_text(proc.stdout, encoding="utf-8")
    check = subprocess.run(
        [
            sys.executable,
            str(ROOT / "eval" / "check_bench_report.py"),
            str(out),
            "--fts-only",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert check.returncode == 0, check.stderr
    payload = json.loads(check.stdout)
    assert payload["fixtures_checked"] == 24