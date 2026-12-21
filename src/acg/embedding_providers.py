"""Pluggable embedding providers (explicit model id on every vector)."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any, Callable

from . import embeddings as _hash


@dataclass(frozen=True)
class EmbeddingProvider:
    provider_id: str
    dimension: int
    description: str
    embed_text_fn: Callable[[str], list[float]]

    def embed_text(self, text: str) -> list[float]:
        return self.embed_text_fn(text)

    def embed_node(self, node: dict[str, Any]) -> list[float]:
        props = node.get("props") or {}
        override = props.get("_acg_embedding")
        if isinstance(override, dict) and self.provider_id == "props-supplied-v1":
            vec = override.get("vector")
            if isinstance(vec, list) and vec and all(isinstance(x, (int, float)) for x in vec):
                return [float(x) for x in vec]
        blob = f"{node.get('label', '')} {json.dumps(props, sort_keys=True)}"
        return self.embed_text(blob)


def _props_supplied_text(text: str) -> list[float]:
    return _hash.embed_text(text)


_REGISTRY: dict[str, EmbeddingProvider] = {
    "acg-hash-v1": EmbeddingProvider(
        provider_id="acg-hash-v1",
        dimension=48,
        description="Deterministic SHA256 token hash (default, no network).",
        embed_text_fn=_hash.embed_text,
    ),
    "props-supplied-v1": EmbeddingProvider(
        provider_id="props-supplied-v1",
        dimension=48,
        description="Use props._acg_embedding.vector when present; else acg-hash-v1 fallback.",
        embed_text_fn=_props_supplied_text,
    ),
}


def list_providers() -> list[dict[str, Any]]:
    return [
        {
            "provider_id": p.provider_id,
            "dimension": p.dimension,
            "description": p.description,
        }
        for p in _REGISTRY.values()
    ]


def get_provider(provider_id: str | None = None) -> EmbeddingProvider:
    pid = provider_id or os.environ.get("ACG_EMBEDDING_PROVIDER", "acg-hash-v1")
    if pid not in _REGISTRY:
        raise ValueError(
            f"unknown embedding provider {pid!r}; choose from {sorted(_REGISTRY)}"
        )
    return _REGISTRY[pid]


def active_provider_id() -> str:
    return get_provider().provider_id