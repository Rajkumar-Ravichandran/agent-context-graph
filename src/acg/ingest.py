"""JSONL ingest."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import validate_edge, validate_node
from .store import GraphStore


def ingest_jsonl(
    store: GraphStore,
    path: Path,
    *,
    namespace: str,
) -> dict[str, int]:
    counts = {"nodes": 0, "edges": 0}
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"line {lineno}: invalid JSON") from exc
        if not isinstance(row, dict):
            raise ValueError(f"line {lineno}: must be a JSON object")
        kind = row.get("record_type", "node")
        if kind == "node":
            node = validate_node(row, namespace=namespace)
            store.upsert_node(node)
            counts["nodes"] += 1
        elif kind == "edge":
            edge = validate_edge(row, namespace=namespace)
            store.upsert_edge(edge)
            counts["edges"] += 1
        else:
            raise ValueError(f"line {lineno}: record_type must be node or edge")
    return counts


def ingest_batch(
    store: GraphStore,
    items: list[dict[str, Any]],
    *,
    namespace: str,
) -> dict[str, int]:
    counts = {"nodes": 0, "edges": 0}
    for index, row in enumerate(items, start=1):
        if not isinstance(row, dict):
            raise ValueError(f"item {index} must be an object")
        kind = row.get("record_type", "node")
        if kind == "node":
            store.upsert_node(validate_node(row, namespace=namespace))
            counts["nodes"] += 1
        elif kind == "edge":
            store.upsert_edge(validate_edge(row, namespace=namespace))
            counts["edges"] += 1
        else:
            raise ValueError(f"item {index}: record_type must be node or edge")
    return counts