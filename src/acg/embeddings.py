"""Deterministic local vectors (no external model) for optional hybrid ranking."""

from __future__ import annotations

import hashlib
import json
import math
import re
from typing import Any


MODEL_ID = "acg-hash-v1"
_DIM = 48


def embed_text(text: str) -> list[float]:
    tokens = re.findall(r"[a-z0-9_]+", text.lower())
    if not tokens:
        tokens = [""]
    vec = [0.0] * _DIM
    for token in tokens[:64]:
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        for i in range(_DIM):
            vec[i] += (digest[i % len(digest)] - 128) / 128.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 6) for v in vec]


def embed_node(node: dict[str, Any]) -> list[float]:
    blob = f"{node.get('label', '')} {json.dumps(node.get('props', {}), sort_keys=True)}"
    return embed_text(blob)


def cosine(a: list[float], b: list[float]) -> float:
    if len(a) != len(b):
        return 0.0
    return sum(x * y for x, y in zip(a, b))