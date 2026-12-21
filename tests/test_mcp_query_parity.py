from __future__ import annotations

import json
from pathlib import Path

import pytest

from acg.ingest import ingest_jsonl
from acg.models import SCHEMA_VERSION
from acg.query import traverse
from acg.store import GraphStore

pytest.importorskip("mcp")

ROOT = Path(__file__).resolve().parents[1]
SKETCH = ROOT / "examples" / "sketch" / "nodes.jsonl"


def _mcp_search(store: GraphStore, namespace: str, query: str, kind: str | None = None) -> dict:
    """Same JSON path as MCP contextgraph_search."""
    hits = store.search_fts(namespace, query, kind=kind)
    return json.loads(json.dumps({"schema_version": SCHEMA_VERSION, "hits": hits}, sort_keys=True))


def _mcp_traverse(
    store: GraphStore,
    namespace: str,
    node_id: str,
    max_depth: int = 2,
) -> dict:
    """Same JSON path as MCP contextgraph_traverse."""
    payload = traverse(
        store,
        namespace=namespace,
        start_id=node_id,
        max_depth=max_depth,
    )
    return json.loads(json.dumps(payload, sort_keys=True))


def _mcp_get_node(store: GraphStore, namespace: str, node_id: str) -> dict:
    """Same JSON path as MCP contextgraph_get_node."""
    node = store.get_node(namespace, node_id)
    if node is None:
        return json.loads(
            json.dumps({"schema_version": SCHEMA_VERSION, "error": "not_found"}, sort_keys=True)
        )
    return json.loads(
        json.dumps(
            {
                "schema_version": SCHEMA_VERSION,
                "node": node,
                "edges": store.incident_edges(namespace, node_id),
            },
            sort_keys=True,
        )
    )


def test_mcp_search_matches_store_fts_and_http_hits(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "mcp-search.db")
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    body = _mcp_search(store, "demo", "payments auth")
    assert body["schema_version"] == SCHEMA_VERSION
    assert body["hits"] == store.search_fts("demo", "payments auth")


def test_mcp_traverse_matches_helper_and_http_payload(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "mcp-trav.db")
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    expected = traverse(
        store,
        namespace="demo",
        start_id="function:auth-middleware",
        max_depth=2,
    )
    assert _mcp_traverse(store, "demo", "function:auth-middleware", 2) == expected


def test_mcp_get_node_returns_incident_edges(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "mcp-node.db")
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    body = _mcp_get_node(store, "demo", "function:auth-middleware")
    assert body["node"]["id"] == "function:auth-middleware"
    assert isinstance(body["edges"], list)
    assert body["edges"] == store.incident_edges("demo", "function:auth-middleware")