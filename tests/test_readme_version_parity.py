from __future__ import annotations

import re
from pathlib import Path

import acg

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"


def test_readme_status_line_matches_package_version() -> None:
    text = README.read_text(encoding="utf-8")
    match = re.search(r"\*\*v([0-9]+\.[0-9]+\.[0-9]+)\*\*", text)
    assert match is not None, "README Status section must include **vX.Y.Z**"
    assert match.group(1) == acg.__version__