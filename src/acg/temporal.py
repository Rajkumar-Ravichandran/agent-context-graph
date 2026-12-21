"""Temporal summaries for CLI/MCP."""

from __future__ import annotations

from typing import Any

from .models import SCHEMA_VERSION
from .store import GraphStore


def history_payload(store: GraphStore, namespace: str, entity_id: str) -> dict[str, Any]:
    events = store.list_events(namespace, entity_id)
    revisions = store.list_revisions(namespace, entity_id)
    current = store.get_node(namespace, entity_id)
    return {
        "schema_version": SCHEMA_VERSION,
        "namespace": namespace,
        "entity_id": entity_id,
        "current": current,
        "revisions": revisions,
        "events": events,
    }


def as_of_payload(
    store: GraphStore,
    namespace: str,
    entity_id: str,
    at_ts: str,
) -> dict[str, Any]:
    node = store.get_node_as_of(namespace, entity_id, at_ts)
    return {
        "schema_version": SCHEMA_VERSION,
        "namespace": namespace,
        "entity_id": entity_id,
        "at_ts": at_ts,
        "node": node,
    }


def temporal_summary_payload(
    store: GraphStore, namespace: str, entity_id: str
) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "summary": temporal_summary_text(store, namespace, entity_id),
    }


def temporal_summary_text(store: GraphStore, namespace: str, entity_id: str) -> str:
    payload = history_payload(store, namespace, entity_id)
    lines = [f"Entity {entity_id} ({namespace})"]
    if payload["current"]:
        lines.append(f"Current label: {payload['current']['label']}")
    for ev in payload["events"][-6:]:
        lines.append(f"- {ev['when_ts']}: {ev['what_changed']} ({ev['why_text']})")
    return "\n".join(lines)