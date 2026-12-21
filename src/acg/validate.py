"""JSONL validation against schemas."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import validate_edge, validate_node

_SCHEMAS_DIR = Path(__file__).resolve().parents[2] / "schemas"
_MAX_LINE_BYTES = 256_000
_KIND_FILE = _SCHEMAS_DIR / "node_kinds.json"
_EDGE_RULES_FILE = _SCHEMAS_DIR / "edge_rules.json"


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def allowed_kinds() -> frozenset[str]:
    data = _load_json(_KIND_FILE)
    return frozenset(data["kinds"])


def edge_rules() -> dict[str, list[dict[str, str]]]:
    if not _EDGE_RULES_FILE.exists():
        return {"allowed": []}
    return _load_json(_EDGE_RULES_FILE)


def _node_key(node_id: str, namespace: str, *, per_line_namespace: bool) -> str:
    if per_line_namespace:
        return f"{namespace}:{node_id}"
    return node_id


def validate_jsonl_line(
    row: dict[str, Any],
    *,
    namespace: str,
    lineno: int,
    strict_edges: bool,
    known_nodes: dict[str, str],
    per_line_namespace: bool = False,
) -> None:
    where = f"line {lineno}"
    record_type = row.get("record_type", "node")
    if record_type == "node":
        node = validate_node(row, namespace=namespace, per_line_namespace=per_line_namespace)
        kinds = allowed_kinds()
        if node["kind"] not in kinds:
            raise ValueError(f"{where}: kind {node['kind']!r} not in schema kinds")
        required = _load_json(_KIND_FILE).get("required_props", {}).get(node["kind"], [])
        for key in required:
            if key not in node["props"]:
                raise ValueError(f"{where}: kind {node['kind']} missing prop {key!r}")
        key = _node_key(node["id"], node["namespace"], per_line_namespace=per_line_namespace)
        known_nodes[key] = node["kind"]
        return
    if record_type == "edge":
        edge = validate_edge(row, namespace=namespace, per_line_namespace=per_line_namespace)
        if strict_edges:
            src_key = _node_key(edge["src_id"], edge["namespace"], per_line_namespace=per_line_namespace)
            dst_key = _node_key(edge["dst_id"], edge["namespace"], per_line_namespace=per_line_namespace)
            src_kind = known_nodes.get(src_key)
            dst_kind = known_nodes.get(dst_key)
            if not src_kind or not dst_kind:
                raise ValueError(f"{where}: edge endpoints must be defined earlier in file")
            _check_edge_rule(edge["rel_type"], src_kind, dst_kind, where)
        return
    raise ValueError(f"{where}: record_type must be node or edge")


def _check_edge_rule(rel: str, src_kind: str, dst_kind: str, where: str) -> None:
    rules = edge_rules().get("allowed", [])
    if not rules:
        return
    for rule in rules:
        if (
            rule.get("rel_type") == rel
            and rule.get("src_kind") == src_kind
            and rule.get("dst_kind") == dst_kind
        ):
            return
    raise ValueError(
        f"{where}: edge ({src_kind})-[{rel}]->({dst_kind}) not in edge_rules.json"
    )


def validate_jsonl_file(
    path: Path,
    *,
    namespace: str,
    strict_edges: bool = False,
    per_line_namespace: bool = False,
) -> dict[str, int]:
    known_nodes: dict[str, str] = {}
    counts = {"nodes": 0, "edges": 0}
    for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if len(raw.encode("utf-8")) > _MAX_LINE_BYTES:
            raise ValueError(f"line {lineno}: exceeds {_MAX_LINE_BYTES} bytes")
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        row = json.loads(line)
        if not isinstance(row, dict):
            raise ValueError(f"line {lineno}: must be a JSON object")
        validate_jsonl_line(
            row,
            namespace=namespace,
            lineno=lineno,
            strict_edges=strict_edges,
            known_nodes=known_nodes,
            per_line_namespace=per_line_namespace,
        )
        if row.get("record_type", "node") == "edge":
            counts["edges"] += 1
        else:
            counts["nodes"] += 1
    return counts