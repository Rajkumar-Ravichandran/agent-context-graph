from __future__ import annotations

import json
from pathlib import Path

import pytest

from acg.context import build_context, canonical_context_json
from acg.ingest import ingest_batch, ingest_jsonl
from acg.store import GraphStore

pytest.importorskip("mcp")

ROOT = Path(__file__).resolve().parents[1]
SKETCH = ROOT / "examples" / "sketch" / "nodes.jsonl"


def _mcp_context_payload(
    store: GraphStore,
    *,
    hybrid_embedding: bool,
    memory_scope: dict[str, str] | None = None,
    max_context_bytes: int | None = None,
    task: str = "payments auth middleware",
    start_node_id: str | None = None,
) -> dict:
    """Same JSON path as MCP contextgraph_context (build_context → dumps → loads)."""
    payload = build_context(
        store,
        namespace="demo",
        task=task,
        max_depth=2,
        start_id=start_node_id,
        use_embedding=hybrid_embedding,
        memory_scope=memory_scope,
        max_context_bytes=max_context_bytes,
    )
    encoded = (
        canonical_context_json(payload)
        if max_context_bytes is not None
        else json.dumps(payload, sort_keys=True)
    )
    return json.loads(encoded)


def test_mcp_contextgraph_context_matches_build_context_without_embedding(
    tmp_path: Path,
) -> None:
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


def test_mcp_context_scope_matches_build_context(tmp_path: Path) -> None:
    from acg.ingest import ingest_batch

    store = GraphStore(tmp_path / "mcp-scope.db")
    store.init_schema()
    ingest_batch(
        store,
        [
            {
                "id": "memory:prod",
                "kind": "memory",
                "label": "payments retry policy",
                "props": {"scope": {"domain": "payments", "stage": "prod"}},
            },
            {
                "id": "memory:stage",
                "kind": "memory",
                "label": "payments retry policy",
                "props": {"scope": {"domain": "payments", "stage": "staging"}},
            },
        ],
        namespace="demo",
    )
    scope = {"domain": "payments", "stage": "prod"}
    expected = build_context(
        store,
        namespace="demo",
        task="payments retry policy",
        memory_scope=scope,
    )
    roundtrip = _mcp_context_payload(
        store,
        hybrid_embedding=False,
        memory_scope=scope,
        task="payments retry policy",
    )
    assert roundtrip == expected
    assert {row["node"]["id"] for row in roundtrip["nodes"]} == {"memory:prod"}


def test_mcp_context_byte_budget_matches_build_context(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "mcp-byte-budget.db")
    store.init_schema()
    ingest_batch(
        store,
        [
            {
                "id": "doc:root",
                "kind": "doc",
                "label": "payments incident root",
                "props": {"details": "é" * 1400},
            },
            {
                "id": "doc:child",
                "kind": "doc",
                "label": "payments retry instructions",
                "props": {"details": "short"},
            },
            {
                "record_type": "edge",
                "id": "supports:root-child",
                "src_id": "doc:root",
                "dst_id": "doc:child",
                "rel_type": "SUPPORTED_BY",
            },
        ],
        namespace="demo",
    )
    expected = build_context(
        store,
        namespace="demo",
        task="",
        start_id="doc:root",
        max_depth=2,
        max_context_bytes=1000,
    )
    assert (
        len(canonical_context_json(expected).encode("utf-8"))
        == expected["context_budget"]["serialized_bytes"]
    )
    assert (
        _mcp_context_payload(
            store,
            hybrid_embedding=False,
            task="",
            start_node_id="doc:root",
            max_context_bytes=1000,
        )
        == expected
    )
