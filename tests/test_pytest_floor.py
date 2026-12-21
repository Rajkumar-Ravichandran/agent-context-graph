from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CI_DOC = ROOT / "docs" / "CI.md"
DOCUMENTED_FLOOR = 52


def test_pytest_collection_meets_ci_doc_floor() -> None:
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "--collect-only", "-q"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    count = sum(1 for line in proc.stdout.splitlines() if "::" in line and "test_" in line)
    assert count >= DOCUMENTED_FLOOR, f"collected {count}, floor {DOCUMENTED_FLOOR}"
    text = CI_DOC.read_text(encoding="utf-8")
    match = re.search(r"pytest -q.*?(\d+)\+", text)
    assert match is not None, "docs/CI.md missing pytest N+ row"
    assert count >= int(match.group(1))