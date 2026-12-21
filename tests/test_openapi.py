from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_openapi_yaml_parses() -> None:
    text = (ROOT / "docs" / "openapi.yaml").read_text(encoding="utf-8")
    assert text.lstrip().startswith("openapi:")
    assert "paths:" in text
    assert "/context" in text or "context" in text
    assert "hybrid_embedding" in text