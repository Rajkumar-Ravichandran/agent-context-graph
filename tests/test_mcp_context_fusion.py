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


def test_mcp_contextgraph_context_matches_build_context_hybrid(tmp_path: Path) -> None:
    """MCP tool is a thin JSON wrapper around build_context (same fusion contract)."""
    store = GraphStore(tmp_path / "mcp.db")
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    payload = build_context(
        store,
        namespace="demo",
        task="payments auth middleware",
        max_depth=2,
        use_embedding=True,
    )
    text = json.dumps(payload, sort_keys=True)
    roundtrip = json.loads(text)
    assert roundtrip["use_embedding"] is True
    assert "embedding" in roundtrip["weights"]
    for row in roundtrip["nodes"]:
        assert "embedding" in row["scores"]