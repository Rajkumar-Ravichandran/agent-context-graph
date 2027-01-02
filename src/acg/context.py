"""Hybrid context: FTS seeds + graph traverse with explicit scores."""

from __future__ import annotations

import json
import re
from typing import Any

from .embedding_providers import get_provider
from .embeddings import cosine
from .feedback import task_fingerprint
from .models import SCHEMA_VERSION
from .query import traverse
from .store import GraphStore
from .temporal_util import parse_ts

DEFAULT_W_FTS = 0.50
DEFAULT_W_GRAPH = 0.35
DEFAULT_W_EMB = 0.15


def canonical_context_json(payload: dict[str, Any]) -> str:
    """Serialize context as the compact UTF-8 JSON measured by its byte budget."""
    return json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )


def build_context(
    store: GraphStore,
    *,
    namespace: str,
    task: str,
    start_id: str | None = None,
    max_depth: int = 2,
    rel_types: list[str] | None = None,
    kind: str | None = None,
    w_fts: float | None = None,
    w_graph: float | None = None,
    w_embedding: float | None = None,
    use_embedding: bool = False,
    limit: int = 32,
    memory_scope: dict[str, str] | None = None,
    max_context_bytes: int | None = None,
    at_ts: str | None = None,
    deduplicate_exact: bool = False,
    use_feedback: bool = False,
    include_omitted_node_ids: bool = False,
) -> dict[str, Any]:
    if not task.strip() and not start_id:
        raise ValueError("task or start_id is required")
    if memory_scope is not None and (
        not isinstance(memory_scope, dict)
        or not 1 <= len(memory_scope) <= 16
        or any(
            not isinstance(key, str)
            or not re.fullmatch(r"[a-z][a-z0-9_]{0,31}", key)
            or not isinstance(value, str)
            or not value.strip()
            or len(value) > 128
            for key, value in memory_scope.items()
        )
    ):
        raise ValueError(
            "memory_scope must map 1 to 16 valid keys to non-empty strings"
        )
    if max_context_bytes is not None and (
        not isinstance(max_context_bytes, int)
        or isinstance(max_context_bytes, bool)
        or max_context_bytes < 1
    ):
        raise ValueError("max_context_bytes must be a positive integer")
    if not isinstance(deduplicate_exact, bool):
        raise TypeError("deduplicate_exact must be a boolean")
    if not isinstance(use_feedback, bool):
        raise TypeError("use_feedback must be a boolean")
    if not isinstance(include_omitted_node_ids, bool):
        raise TypeError("include_omitted_node_ids must be a boolean")
    if include_omitted_node_ids and max_context_bytes is None:
        raise ValueError("include_omitted_node_ids requires max_context_bytes")
    if use_feedback and (not task.strip() or at_ts is not None):
        raise ValueError("feedback ranking requires a task and current context")
    feedback_counts = (
        store.context_feedback_counts(namespace, task_fingerprint(task))
        if use_feedback
        else {}
    )
    if at_ts is not None:
        parsed_at = parse_ts(at_ts)
        if parsed_at.tzinfo is None or parsed_at.utcoffset() is None:
            raise ValueError("at_ts must include a timezone")
        if use_embedding:
            raise ValueError(
                "hybrid embeddings are not stored for historical node revisions"
            )

    def memory_matches(node: dict[str, Any]) -> bool:
        return (
            memory_scope is None
            or node.get("kind") != "memory"
            or node.get("props", {}).get("scope") == memory_scope
        )

    if use_embedding:
        w_emb = w_embedding if w_embedding is not None else DEFAULT_W_EMB
        w_fts_eff = w_fts if w_fts is not None else DEFAULT_W_FTS
        w_graph_eff = w_graph if w_graph is not None else DEFAULT_W_GRAPH
    else:
        w_emb = 0.0
        w_fts_eff = w_fts if w_fts is not None else 0.55
        w_graph_eff = w_graph if w_graph is not None else 0.45
    provider = get_provider() if use_embedding else None
    task_vec = provider.embed_text(task) if provider and task.strip() else None

    seed_scores: dict[str, float] = {}
    scope_rejected: set[str] = set()
    if task.strip():
        fts_hits = (
            store.search_fts_as_of(
                namespace,
                task,
                at_ts,
                kind=kind,
                limit=16,
                memory_scope=memory_scope,
            )
            if at_ts is not None
            else store.search_fts(
                namespace, task, kind=kind, limit=16, memory_scope=memory_scope
            )
        )
        seed_scores = {h["node"]["id"]: h["fts_score"] for h in fts_hits}
        if not seed_scores and at_ts is not None:
            tokens = re.findall(r"[A-Za-z0-9_]+", task)[:8]
            for token in tokens:
                for rank, hit in enumerate(
                    store.search_fts_as_of(
                        namespace,
                        token,
                        at_ts,
                        kind=kind,
                        limit=8,
                        memory_scope=memory_scope,
                    ),
                    start=1,
                ):
                    score = hit["fts_score"] / (rank + len(seed_scores))
                    node_id = hit["node"]["id"]
                    seed_scores[node_id] = max(seed_scores.get(node_id, 0.0), score)
        if not seed_scores and at_ts is None:
            tokens = re.findall(r"[A-Za-z0-9_]+", task)
            for token in tokens[:8]:
                for rank, node in enumerate(
                    store.search_keyword(
                        namespace,
                        token,
                        kind=kind,
                        limit=8,
                        memory_scope=memory_scope,
                    ),
                    start=1,
                ):
                    score = 1.0 / (rank + len(seed_scores))
                    prev = seed_scores.get(node["id"], 0.0)
                    seed_scores[node["id"]] = max(prev, score)
    if start_id:
        start_node = (
            store.get_node_as_of(namespace, start_id, at_ts)
            if at_ts is not None
            else store.get_node(namespace, start_id)
        )
        if start_node is not None and memory_matches(start_node):
            seed_scores[start_id] = max(seed_scores.get(start_id, 0.0), 1.0)
        elif start_node is not None and start_node.get("kind") == "memory":
            scope_rejected.add(start_id)
    if not seed_scores:
        if memory_scope is not None:
            raise ValueError("no context seeds match the task and memory_scope")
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
                at_ts=at_ts,
            )
        except ValueError:
            continue
        for edge in walked["edges"]:
            all_edges[edge["id"]] = edge
        for node in walked["nodes"]:
            nid = node["id"]
            if not memory_matches(node):
                scope_rejected.add(nid)
                continue
            depth = _min_depth_from_paths(walked["paths"], seed_id, nid)
            graph_prox = 1.0 / (1.0 + depth)
            local_fts = fts_score if nid == seed_id else seed_scores.get(nid, 0.0)
            emb_score = 0.0
            if task_vec is not None:
                stored = node.get("embedding", {}).get("vector")
                if stored:
                    raw = cosine(task_vec, stored)
                    emb_score = (raw + 1.0) / 2.0
            combined = (
                w_fts_eff * local_fts + w_graph_eff * graph_prox + w_emb * emb_score
            )
            feedback = feedback_counts.get(nid) if node.get("kind") == "memory" else None
            feedback_factor = 1.0
            if feedback is not None:
                posterior = (feedback["helpful"] + 1) / (feedback["total"] + 2)
                feedback_factor = 0.5 + posterior
                combined *= feedback_factor
            existing = merged_nodes.get(nid)
            scores = {
                "fts": round(local_fts, 6),
                "graph_proximity": round(graph_prox, 6),
                "combined": round(combined, 6),
            }
            if use_feedback:
                scores["feedback_factor"] = round(feedback_factor, 6)
                scores["feedback_total"] = feedback["total"] if feedback else 0
                scores["feedback_helpful"] = feedback["helpful"] if feedback else 0
            if use_embedding:
                scores["embedding"] = round(emb_score, 6)
            if existing is None or existing["scores"]["combined"] < combined:
                merged_nodes[nid] = {"node": node, "scores": scores}

    ranked_all = sorted(
        merged_nodes.values(),
        key=lambda x: x["scores"]["combined"],
        reverse=True,
    )
    deduplicated_node_ids: list[str] = []
    if deduplicate_exact:
        duplicate_groups: dict[str, list[dict[str, Any]]] = {}
        for row in ranked_all:
            node = row["node"]
            if node.get("kind") == "memory":
                signature = json.dumps(
                    {
                        "label": node.get("label"),
                        "props": node.get("props", {}),
                        "valid_from": node.get("valid_from"),
                        "valid_to": node.get("valid_to"),
                    },
                    sort_keys=True,
                    separators=(",", ":"),
                    ensure_ascii=False,
                )
                duplicate_groups.setdefault(signature, []).append(row)
        removed_ids: set[str] = set()
        for rows in duplicate_groups.values():
            if len(rows) < 2:
                continue
            isolated = [
                row
                for row in rows
                if not store.neighbors(
                    namespace, row["node"]["id"], at_ts=at_ts
                )
            ]
            if len(isolated) < 2:
                continue
            representative = next(
                (row for row in isolated if row["node"]["id"] == start_id),
                isolated[0],
            )
            removed_ids.update(
                row["node"]["id"]
                for row in isolated
                if row["node"]["id"] != representative["node"]["id"]
            )
        deduplicated_node_ids = [
            row["node"]["id"] for row in ranked_all if row["node"]["id"] in removed_ids
        ]
        ranked = [
            row for row in ranked_all if row["node"]["id"] not in removed_ids
        ][:limit]
    else:
        ranked = ranked_all[:limit]
    retained_ids = {row["node"]["id"] for row in ranked}

    weights: dict[str, float] = {"fts": w_fts_eff, "graph_proximity": w_graph_eff}
    if use_embedding:
        weights["embedding"] = w_emb

    out: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "namespace": namespace,
        "task": task,
        "weights": weights,
        "use_embedding": use_embedding,
        "seeds": (
            [
                node_id
                for node_id in seed_scores
                if node_id in retained_ids
                and node_id not in deduplicated_node_ids
            ]
            if at_ts is not None
            else [
                node_id
                for node_id in seed_scores
                if node_id not in deduplicated_node_ids
            ]
        ),
        "nodes": ranked,
        "edges": [
            edge
            for edge in all_edges.values()
            if edge["src_id"] not in scope_rejected
            and edge["dst_id"] not in scope_rejected
            and (
                at_ts is None
                or (
                    edge["src_id"] in retained_ids
                    and edge["dst_id"] in retained_ids
                )
            )
        ],
    }
    if at_ts is not None:
        out["at_ts"] = at_ts
    if memory_scope is not None:
        out["memory_scope"] = memory_scope
    if use_embedding:
        out["embedding_model"] = provider.provider_id if provider else None
    if deduplicate_exact:
        out["deduplicated_node_ids"] = deduplicated_node_ids
    if use_feedback:
        out["use_feedback"] = True
    if max_context_bytes is not None:
        return _apply_context_byte_budget(
            out,
            total_ranked_nodes=len(merged_nodes) - len(deduplicated_node_ids),
            max_bytes=max_context_bytes,
            include_omitted_node_ids=include_omitted_node_ids,
            ranked_node_ids=[
                row["node"]["id"]
                for row in ranked_all
                if row["node"]["id"] not in deduplicated_node_ids
            ],
        )
    return out


def _apply_context_byte_budget(
    payload: dict[str, Any],
    *,
    total_ranked_nodes: int,
    max_bytes: int,
    include_omitted_node_ids: bool = False,
    ranked_node_ids: list[str] | None = None,
) -> dict[str, Any]:
    """Keep whole ranked nodes under a canonical compact-JSON UTF-8 byte cap."""
    candidates: list[tuple[dict[str, Any], bool]] = []
    for row in payload["nodes"]:
        node = dict(row["node"])
        had_embedding = "embedding" in node
        node.pop("embedding", None)
        candidates.append(({**row, "node": node}, had_embedding))

    budgeted: dict[str, Any] = {
        **payload,
        "seeds": [],
        "nodes": [],
        "edges": [],
        "context_budget": {
            "max_bytes": max_bytes,
            "serialized_bytes": 0,
            "nodes_omitted": total_ranked_nodes,
            "edges_omitted": len(payload["edges"]),
            "node_embedding_payloads_removed": 0,
        },
    }
    if include_omitted_node_ids:
        budgeted["context_budget"]["omitted_node_ids"] = []
        if ranked_node_ids is None or len(ranked_node_ids) != total_ranked_nodes:
            raise ValueError("omitted node IDs do not match the ranked node count")

    def update_counts(
        nodes: list[dict[str, Any]],
        edges: list[dict[str, Any]],
        embedding_count: int,
    ) -> int:
        node_ids = {row["node"]["id"] for row in nodes}
        budgeted["nodes"] = nodes
        budgeted["edges"] = [
            edge
            for edge in payload["edges"]
            if edge["src_id"] in node_ids and edge["dst_id"] in node_ids
        ]
        budgeted["seeds"] = [seed for seed in payload["seeds"] if seed in node_ids]
        budget = budgeted["context_budget"]
        budget["nodes_omitted"] = total_ranked_nodes - len(nodes)
        budget["edges_omitted"] = len(payload["edges"]) - len(budgeted["edges"])
        budget["node_embedding_payloads_removed"] = embedding_count
        if include_omitted_node_ids:
            budget["omitted_node_ids"] = [
                node_id for node_id in ranked_node_ids if node_id not in node_ids
            ]
        return _set_serialized_size(budgeted)

    if update_counts([], [], 0) > max_bytes:
        raise ValueError("max_context_bytes is too small for context metadata")

    kept: list[dict[str, Any]] = []
    removed_embeddings = 0
    for candidate, had_embedding in candidates:
        trial_nodes = [*kept, candidate]
        trial_embedding_count = removed_embeddings + int(had_embedding)
        if update_counts(trial_nodes, [], trial_embedding_count) <= max_bytes:
            kept = trial_nodes
            removed_embeddings = trial_embedding_count
        else:
            update_counts(kept, [], removed_embeddings)

    update_counts(kept, [], removed_embeddings)
    return budgeted


def _set_serialized_size(payload: dict[str, Any]) -> int:
    budget = payload["context_budget"]
    budget["serialized_bytes"] = 0
    for _ in range(8):
        size = len(canonical_context_json(payload).encode("utf-8"))
        if budget["serialized_bytes"] == size:
            return size
        budget["serialized_bytes"] = size
    raise RuntimeError("context byte count did not stabilize")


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
