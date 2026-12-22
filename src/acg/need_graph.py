"""Runtime need-graph evidence checks (TraceBench / discover semantics)."""

from __future__ import annotations

from typing import Any

from .models import SCHEMA_VERSION
from .query import traverse
from .store import GraphStore


def check_need_graph_evidence(
    store: GraphStore,
    *,
    namespace: str,
    start_id: str,
    required_evidence: list[str],
    max_depth: int = 3,
) -> dict[str, Any]:
    """Return whether required_evidence node ids are reachable from start_id via traverse."""
    if max_depth < 0 or max_depth > 12:
        raise ValueError("max_depth must be between 0 and 12")
    required = sorted(set(required_evidence))
    walked = traverse(
        store,
        namespace=namespace,
        start_id=start_id,
        max_depth=max_depth,
    )
    reachable = {n["id"] for n in walked["nodes"]}
    missing = sorted(set(required) - reachable)
    return {
        "schema_version": SCHEMA_VERSION,
        "namespace": namespace,
        "start_id": start_id,
        "max_depth": max_depth,
        "required_evidence": required,
        "evidence_ok": not missing,
        "missing_evidence": missing,
        "reachable_node_count": len(reachable),
    }