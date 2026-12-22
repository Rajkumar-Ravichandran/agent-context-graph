from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "hub_release_sync.sh"


def test_hub_release_sync_invokes_companion_sync_and_trend_row() -> None:
    text = SCRIPT.read_text(encoding="utf-8")
    assert "sync_hub_companion_version.py" in text
    assert "print_hub_trend_row.py" in text
    assert "HUB_ROOT" in text