from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRIMITIVES = ROOT / "docs" / "PRIMITIVES.md"


def test_primitives_cited_test_modules_exist() -> None:
    text = PRIMITIVES.read_text(encoding="utf-8")
    cited = set(re.findall(r"`(tests/[^`]+\.py)`", text))
    missing = [rel for rel in sorted(cited) if not (ROOT / rel).is_file()]
    assert not missing, missing