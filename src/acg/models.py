"""Validated graph primitives (schema_version 1)."""

from __future__ import annotations

from enum import Enum
from typing import Any

SCHEMA_VERSION = 1


class NodeKind(str, Enum):
    DECISION = "decision"
    TRACE = "trace"
    DOC = "doc"
    RELATIONSHIP = "relationship"
    MEMORY = "memory"
    KNOWLEDGE = "knowledge"
    ENTITY = "entity"


_KINDS = frozenset(k.value for k in NodeKind)


def validate_node(
    row: dict[str, Any],
    *,
    namespace: str,
    per_line_namespace: bool = False,
) -> dict[str, Any]:
    node_id = row.get("id")
    kind = row.get("kind")
    label = row.get("label")
    if not isinstance(node_id, str) or not node_id.strip():
        raise ValueError("node id must be a non-empty string")
    if not isinstance(kind, str) or kind not in _KINDS:
        raise ValueError(f"node kind must be one of {sorted(_KINDS)}")
    if not isinstance(label, str) or not label.strip():
        raise ValueError("node label must be a non-empty string")
    props = row.get("props", {})
    if not isinstance(props, dict):
        raise ValueError("node props must be an object")
    ns = row.get("namespace", namespace)
    if per_line_namespace:
        if not isinstance(ns, str) or not ns.strip():
            raise ValueError("node namespace must be a non-empty string")
        namespace = ns
    elif ns != namespace:
        raise ValueError(f"node namespace must match {namespace!r}")
    out: dict[str, Any] = {
        "id": node_id,
        "namespace": namespace,
        "kind": kind,
        "label": label,
        "props": props,
    }
    for key in ("valid_from", "valid_to"):
        if key in row and row[key] is not None and not isinstance(row[key], str):
            raise ValueError(f"node {key} must be a string when provided")
        if key in row and row[key]:
            out[key] = row[key]
    return out


def validate_edge(
    row: dict[str, Any],
    *,
    namespace: str,
    per_line_namespace: bool = False,
) -> dict[str, Any]:
    edge_id = row.get("id")
    src = row.get("src_id")
    dst = row.get("dst_id")
    rel = row.get("rel_type")
    if not isinstance(edge_id, str) or not edge_id.strip():
        raise ValueError("edge id must be a non-empty string")
    for name, val in (("src_id", src), ("dst_id", dst), ("rel_type", rel)):
        if not isinstance(val, str) or not val.strip():
            raise ValueError(f"edge {name} must be a non-empty string")
    props = row.get("props", {})
    if not isinstance(props, dict):
        raise ValueError("edge props must be an object")
    ns = row.get("namespace", namespace)
    if per_line_namespace:
        if not isinstance(ns, str) or not ns.strip():
            raise ValueError("edge namespace must be a non-empty string")
        namespace = ns
    elif ns != namespace:
        raise ValueError(f"edge namespace must match {namespace!r}")
    for key in ("valid_from", "valid_to"):
        if row.get(key) is not None and not isinstance(row[key], str):
            raise ValueError(f"edge {key} must be a string when provided")
    return {
        "id": edge_id,
        "namespace": namespace,
        "src_id": src,
        "dst_id": dst,
        "rel_type": rel,
        "props": props,
        **{
            key: row[key]
            for key in ("valid_from", "valid_to")
            if row.get(key) is not None
        },
    }
