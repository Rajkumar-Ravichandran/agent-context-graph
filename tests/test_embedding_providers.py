from __future__ import annotations

import os

import pytest

from acg.embedding_providers import get_provider, list_providers


def test_list_providers_includes_hash() -> None:
    ids = {p["provider_id"] for p in list_providers()}
    assert "acg-hash-v1" in ids
    assert "props-supplied-v1" in ids


def test_unknown_provider_raises() -> None:
    with pytest.raises(ValueError, match="unknown"):
        get_provider("no-such-provider")


def test_props_supplied_uses_vector() -> None:
    os.environ["ACG_EMBEDDING_PROVIDER"] = "props-supplied-v1"
    try:
        p = get_provider()
        node = {
            "label": "ignored",
            "props": {"_acg_embedding": {"vector": [1.0, 0.0, 0.0] + [0.0] * 45}},
        }
        vec = p.embed_node(node)
        assert vec[0] == 1.0
    finally:
        os.environ.pop("ACG_EMBEDDING_PROVIDER", None)