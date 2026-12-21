from __future__ import annotations

import json
from pathlib import Path

import pytest

from acg.ingest import ingest_jsonl
from acg.store import GraphStore
from acg.models import SCHEMA_VERSION
from acg.temporal import as_of_payload, history_payload, temporal_summary_text

pytest.importorskip("mcp")

ROOT = Path(__file__).resolve().parents[1]
SKETCH = ROOT / "examples" / "sketch" / "nodes.jsonl"


def _mcp_json(payload: dict) -> dict:
    return json.loads(json.dumps(payload, sort_keys=True))


def _mcp_history(store: GraphStore, namespace: str, entity_id: str) -> dict:
    """Same JSON path as MCP contextgraph_history."""
    payload = history_payload(store, namespace, entity_id)
    return _mcp_json(payload)


def _mcp_as_of(store: GraphStore, namespace: str, entity_id: str, at_ts: str) -> dict:
    """Same JSON path as MCP contextgraph_as_of."""
    return _mcp_json(as_of_payload(store, namespace, entity_id, at_ts))


def test_mcp_history_matches_history_payload(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "mcp-hist.db")
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    assert _mcp_history(store, "demo", "function:auth-middleware") == _mcp_json(
        history_payload(store, "demo", "function:auth-middleware")
    )


def test_mcp_as_of_matches_as_of_payload(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "mcp-asof.db")
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    at_ts = "2025-12-01T00:00:00Z"
    assert _mcp_as_of(store, "demo", "decision:auth-middleware", at_ts) == _mcp_json(
        as_of_payload(store, "demo", "decision:auth-middleware", at_ts)
    )


def _mcp_temporal_summary(store: GraphStore, namespace: str, entity_id: str) -> dict:
    """Same JSON path as MCP contextgraph_temporal_summary."""
    text = temporal_summary_text(store, namespace, entity_id)
    return _mcp_json({"schema_version": SCHEMA_VERSION, "summary": text})


def test_mcp_temporal_summary_matches_helper(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "mcp-tsum.db")
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    entity_id = "function:auth-middleware"
    body = _mcp_temporal_summary(store, "demo", entity_id)
    assert body["schema_version"] == SCHEMA_VERSION
    assert entity_id in body["summary"]
    assert "Current label:" in body["summary"]