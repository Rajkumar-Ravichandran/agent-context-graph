from __future__ import annotations

import re
from pathlib import Path

import acg

ROOT = Path(__file__).resolve().parents[1]
OPENAPI = ROOT / "docs" / "openapi.yaml"


def test_openapi_yaml_parses() -> None:
    text = OPENAPI.read_text(encoding="utf-8")
    assert text.lstrip().startswith("openapi:")
    assert "paths:" in text
    assert "/context" in text or "context" in text
    assert "hybrid_embedding" in text


def test_openapi_info_version_matches_package() -> None:
    text = OPENAPI.read_text(encoding="utf-8")
    match = re.search(r"^\s*version:\s*([^\s#]+)\s*$", text, re.MULTILINE)
    assert match is not None
    assert match.group(1) == acg.__version__


def test_openapi_lists_all_serve_routes() -> None:
    text = OPENAPI.read_text(encoding="utf-8")
    for path in (
        "/health",
        "/v1/search",
        "/v1/traverse",
        "/v1/context",
        "/v1/node",
        "/v1/history",
        "/v1/as-of",
        "/v1/temporal-summary",
    ):
        assert path in text
    assert "name: at_ts" in text
