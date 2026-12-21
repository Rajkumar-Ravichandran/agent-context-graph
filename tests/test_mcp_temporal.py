from __future__ import annotations

import json
from pathlib import Path

import pytest

from acg.ingest import ingest_jsonl
from acg.store import GraphStore
from acg.temporal import as_of_payload, history_payload

pytest.importorskip("mcp")

ROOT = Path(__file__).resolve().parents[1]
SKETCH = ROOT / "examples" / "sketch" / "nodes.jsonl"


def _mcp_json(payload: dict) -> dict:
    return json.loads(json.dumps(payload, sort_keys=True))


def test_mcp_history_matches_history_payload(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "mcp-hist.db")
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    expected = history_payload(store, "demo", "function:auth-middleware")
    roundtrip = _mcp_json(expected)
    assert roundtrip == _mcp_json(history_payload(store, "demo", "function:auth-middleware"))


def test_mcp_as_of_matches_as_of_payload(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "mcp-asof.db")
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    at_ts = "2025-12-01T00:00:00Z"
    expected = as_of_payload(store, "demo", "decision:auth-middleware", at_ts)
    assert _mcp_json(expected) == _mcp_json(
        as_of_payload(store, "demo", "decision:auth-middleware", at_ts)
    )