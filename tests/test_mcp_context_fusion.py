from __future__ import annotations

import json
from pathlib import Path

import pytest

from acg.context import build_context
from acg.ingest import ingest_jsonl
from acg.store import GraphStore

pytest.importorskip("mcp")

ROOT = Path(__file__).resolve().parents[1]
SKETCH = ROOT / "examples" / "sketch" / "nodes.jsonl"


def _mcp_context_payload(store: GraphStore, *, hybrid_embedding: bool) -> dict:
    """Same JSON path as MCP contextgraph_context (build_context → dumps → loads)."""
    payload = build_context(
        store,
        namespace="demo",
        task="payments auth middleware",
        max_depth=2,
        use_embedding=hybrid_embedding,
    )
    return json.loads(json.dumps(payload, sort_keys=True))


def test_mcp_contextgraph_context_matches_build_context_without_embedding(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "mcp-fts.db")
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    expected = build_context(
        store,
        namespace="demo",
        task="payments auth middleware",
        max_depth=2,
        use_embedding=False,
    )
    assert _mcp_context_payload(store, hybrid_embedding=False) == expected
    assert expected["use_embedding"] is False


def test_mcp_contextgraph_context_matches_build_context_hybrid(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "mcp.db")
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    expected = build_context(
        store,
        namespace="demo",
        task="payments auth middleware",
        max_depth=2,
        use_embedding=True,
    )
    roundtrip = _mcp_context_payload(store, hybrid_embedding=True)
    assert roundtrip == expected
    assert roundtrip["use_embedding"] is True
    assert "embedding" in roundtrip["weights"]
    for row in roundtrip["nodes"]:
        assert "embedding" in row["scores"]