"""Hybrid context: FTS seeds + graph traverse with explicit scores."""

from __future__ import annotations

import re
from typing import Any

from .models import SCHEMA_VERSION
from .query import traverse
from .store import GraphStore

DEFAULT_W_FTS = 0.55
DEFAULT_W_GRAPH = 0.45


def build_context(
    store: GraphStore,
    *,
    namespace: str,
    task: str,
    start_id: str | None = None,
    max_depth: int = 2,
    rel_types: list[str] | None = None,
    kind: str | None = None,
    w_fts: float = DEFAULT_W_FTS,
    w_graph: float = DEFAULT_W_GRAPH,
    limit: int = 32,
) -> dict[str, Any]:
    if not task.strip() and not start_id:
        raise ValueError("task or start_id is required")
    seed_scores: dict[str, float] = {}
    if task.strip():
        fts_hits = store.search_fts(namespace, task, kind=kind, limit=16)
        seed_scores = {h["node"]["id"]: h["fts_score"] for h in fts_hits}
        if not seed_scores:
            tokens = re.findall(r"[A-Za-z0-9_]+", task)
            for token in tokens[:8]:
                for rank, node in enumerate(
                    store.search_keyword(namespace, token, kind=kind, limit=8),
                    start=1,
                ):
                    score = 1.0 / (rank + len(seed_scores))
                    prev = seed_scores.get(node["id"], 0.0)
                    seed_scores[node["id"]] = max(prev, score)
    if start_id:
        seed_scores[start_id] = max(seed_scores.get(start_id, 0.0), 1.0)
    if not seed_scores:
        raise ValueError("no seed nodes from FTS or --from")

    merged_nodes: dict[str, dict[str, Any]] = {}
    all_edges: dict[str, dict[str, Any]] = {}
    for seed_id, fts_score in seed_scores.items():
        try:
            walked = traverse(
                store,
                namespace=namespace,
                start_id=seed_id,
                max_depth=max_depth,
                rel_types=rel_types,
            )
        except ValueError:
            continue
        for edge in walked["edges"]:
            all_edges[edge["id"]] = edge
        for node in walked["nodes"]:
            nid = node["id"]
            depth = _min_depth_from_paths(walked["paths"], seed_id, nid)
            graph_prox = 1.0 / (1.0 + depth)
            local_fts = fts_score if nid == seed_id else seed_scores.get(nid, 0.0)
            combined = w_fts * local_fts + w_graph * graph_prox
            existing = merged_nodes.get(nid)
            if existing is None or existing["scores"]["combined"] < combined:
                merged_nodes[nid] = {
                    "node": node,
                    "scores": {
                        "fts": round(local_fts, 6),
                        "graph_proximity": round(graph_prox, 6),
                        "combined": round(combined, 6),
                    },
                }

    ranked = sorted(
        merged_nodes.values(),
        key=lambda x: x["scores"]["combined"],
        reverse=True,
    )[:limit]

    return {
        "schema_version": SCHEMA_VERSION,
        "namespace": namespace,
        "task": task,
        "weights": {"fts": w_fts, "graph_proximity": w_graph},
        "seeds": list(seed_scores.keys()),
        "nodes": ranked,
        "edges": list(all_edges.values()),
    }


def _min_depth_from_paths(
    paths: list[list[str]],
    seed: str,
    target: str,
) -> int:
    best = 99
    for path in paths:
        if target not in path or seed not in path:
            continue
        try:
            si = path.index(seed)
            ti = path.index(target)
        except ValueError:
            continue
        best = min(best, abs(ti - si))
    if target == seed:
        return 0
    return best