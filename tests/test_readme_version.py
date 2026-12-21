from __future__ import annotations

import re
from pathlib import Path

import acg

ROOT = Path(__file__).resolve().parents[1]


def test_readme_status_mentions_package_version() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert f"**v{acg.__version__}**" in readme
    assert "EVAL_SPINE" in readme