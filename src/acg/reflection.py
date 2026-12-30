"""Build deterministic, evidence-linked memory reflection reports."""

from __future__ import annotations

from typing import Any

from .models import SCHEMA_VERSION
from .store import GraphStore

SUPPORTS_RELATION = "SUPPORTED_BY"
CONTRADICTS_RELATION = "CONTRADICTED_BY"


def reflect_on_observation(
    store: GraphStore,
    *,
    namespace: str,
    observation_id: str,
    at_ts: str | None = None,
) -> dict[str, Any]:
    """Summarize explicit evidence edges for one memory or knowledge node.

    This reports graph state only. It does not judge evidence quality, assign confidence,
    or establish whether the observation is true.
    """
    observation = (
        store.get_node_as_of(namespace, observation_id, at_ts)
        if at_ts is not None
        else store.get_node(namespace, observation_id)
    )
    if observation is None:
        raise ValueError(f"unknown observation {observation_id!r} in namespace {namespace!r}")
    if observation["kind"] not in {"memory", "knowledge"}:
        raise ValueError("observation node must have kind 'memory' or 'knowledge'")

    evidence_by_relation: dict[str, dict[str, dict[str, Any]]] = {
        SUPPORTS_RELATION: {},
        CONTRADICTS_RELATION: {},
    }
    for edge, other in store.neighbors(
        namespace,
        observation_id,
        rel_types=frozenset(evidence_by_relation),
        at_ts=at_ts,
    ):
        if edge["src_id"] != observation_id:
            continue
        relation_evidence = evidence_by_relation[edge["rel_type"]]
        row = relation_evidence.setdefault(
            other["id"],
            {
                "evidence_id": other["id"],
                "kind": other["kind"],
                "label": other["label"],
                "edge_ids": [],
                "edge_periods": [],
                "valid_from": other.get("valid_from"),
                "valid_to": other.get("valid_to"),
            },
        )
        row["edge_ids"].append(edge["id"])
        row["edge_periods"].append(
            {
                "edge_id": edge["id"],
                "valid_from": edge.get("valid_from"),
                "valid_to": edge.get("valid_to"),
            }
        )

    supporting = sorted(
        evidence_by_relation[SUPPORTS_RELATION].values(), key=lambda row: row["evidence_id"]
    )
    contradicting = sorted(
        evidence_by_relation[CONTRADICTS_RELATION].values(), key=lambda row: row["evidence_id"]
    )
    for row in supporting + contradicting:
        row["edge_ids"].sort()
        row["edge_periods"].sort(key=lambda period: period["edge_id"])
    if supporting and contradicting:
        status = "contested"
    elif supporting:
        status = "support_recorded"
    elif contradicting:
        status = "contradiction_recorded"
    else:
        status = "unsubstantiated"

    result: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "namespace": namespace,
        "observation": {
            "id": observation["id"],
            "kind": observation["kind"],
            "label": observation["label"],
            "valid_from": observation.get("valid_from"),
            "valid_to": observation.get("valid_to"),
        },
        "status": status,
        "supporting_evidence": supporting,
        "contradicting_evidence": contradicting,
        "counts": {
            "supporting_evidence_nodes": len(supporting),
            "contradicting_evidence_nodes": len(contradicting),
            "distinct_evidence_nodes": len(
                {row["evidence_id"] for row in supporting + contradicting}
            ),
        },
        "interpretation": (
            "Status and counts describe explicit graph relationships. They do not score evidence, "
            "measure confidence, resolve conflicts, or establish truth."
        ),
    }
    if at_ts is not None:
        result["at_ts"] = at_ts
    return result
