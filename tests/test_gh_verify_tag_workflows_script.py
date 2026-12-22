from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "gh_verify_tag_workflows.sh"


def test_gh_verify_accepts_explicit_tag_and_wait_flag() -> None:
    text = SCRIPT.read_text(encoding="utf-8")
    assert "v*)" in text or 'v*)' in text
    assert "--wait" in text
    assert '${TAG}^{commit}' in text or "${TAG}^{commit}" in text
    assert "portfolio-upstream" in text