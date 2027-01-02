"""Traverse and structured query results."""

from __future__ import annotations

from typing import Any

from .models import SCHEMA_VERSION
from .store import GraphStore
from .temporal_util import parse_ts


def traverse(
    store: GraphStore,
    *,
    namespace: str,
    start_id: str,
    max_depth: int = 4,
    rel_types: list[str] | None = None,
    at_ts: str | None = None,
) -> dict[str, Any]:
    if max_depth < 0 or max_depth > 12:
        raise ValueError("max_depth must be between 0 and 12")
    if at_ts is not None:
        parsed_at = parse_ts(at_ts)
        if parsed_at.tzinfo is None or parsed_at.utcoffset() is None:
            raise ValueError("at_ts must include a timezone")
    allow = frozenset(rel_types) if rel_types else None
    root = (
        store.get_node_as_of(namespace, start_id, at_ts)
        if at_ts is not None
        else store.get_node(namespace, start_id)
    )
    if root is None:
        raise ValueError(f"unknown node {start_id!r} in namespace {namespace!r}")

    seen_nodes: dict[str, dict[str, Any]] = {}
    seen_edges: dict[str, dict[str, Any]] = {}
    paths: list[list[str]] = []
    frontier: list[tuple[str, list[str]]] = [(start_id, [start_id])]
    path_limit_reached = False

    for _ in range(max_depth + 1):
        if not frontier:
            break
        next_frontier: list[tuple[str, list[str]]] = []
        for node_id, path in frontier:
            for edge, other in store.neighbors(
                namespace, node_id, rel_types=allow, at_ts=at_ts
            ):
                seen_edges[edge["id"]] = edge
                seen_nodes[other["id"]] = other
                if other["id"] in path:
                    continue
                new_path = [*path, other["id"]]
                paths.append(new_path)
                if len(paths) == 48:
                    path_limit_reached = True
                    break
                if len(new_path) <= max_depth:
                    next_frontier.append((other["id"], new_path))
            if path_limit_reached:
                break
        if path_limit_reached:
            break
        frontier = next_frontier

    if path_limit_reached and max_depth:
        # Keep the full reachable node and edge result, but do not enumerate
        # additional simple paths after the response path limit is satisfied.
        visited = {start_id}
        frontier_ids = [start_id]
        for _ in range(max_depth):
            next_ids: list[str] = []
            for node_id in frontier_ids:
                for edge, other in store.neighbors(
                    namespace, node_id, rel_types=allow, at_ts=at_ts
                ):
                    seen_edges[edge["id"]] = edge
                    seen_nodes[other["id"]] = other
                    if other["id"] not in visited:
                        visited.add(other["id"])
                        next_ids.append(other["id"])
            frontier_ids = next_ids
            if not frontier_ids:
                break

    seen_nodes[start_id] = root

    payload = {
        "schema_version": SCHEMA_VERSION,
        "namespace": namespace,
        "start_id": start_id,
        "max_depth": max_depth,
        "nodes": list(seen_nodes.values()),
        "edges": list(seen_edges.values()),
        "paths": paths,
    }
    if at_ts is not None:
        payload["at_ts"] = at_ts
    return payload
