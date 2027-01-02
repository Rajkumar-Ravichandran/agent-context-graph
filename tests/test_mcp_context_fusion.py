from __future__ import annotations

import json
import sys
from pathlib import Path
from types import ModuleType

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
    include_omitted_node_ids: bool = False,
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
        include_omitted_node_ids=include_omitted_node_ids,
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
        include_omitted_node_ids=True,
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
            include_omitted_node_ids=True,
        )
        == expected
    )
    assert "doc:root" in expected["context_budget"]["omitted_node_ids"]


def test_stdio_mcp_budgeted_context_returns_exact_compact_bytes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from acg import mcp_server

    store = GraphStore(tmp_path / "mcp-stdio-byte-budget.db")
    store.init_schema()
    ingest_batch(
        store,
        [{"id": "doc:root", "kind": "doc", "label": "café payments"}],
        namespace="demo",
    )

    class FakeFastMCP:
        last_instance = None

        def __init__(self, _name: str) -> None:
            self.tools = {}
            type(self).last_instance = self

        def tool(self):
            def register(function):
                self.tools[function.__name__] = function
                return function

            return register

        def run(self, *, transport: str) -> None:
            assert transport == "stdio"

    mcp_module = ModuleType("mcp")
    server_module = ModuleType("mcp.server")
    fastmcp_module = ModuleType("mcp.server.fastmcp")
    fastmcp_module.FastMCP = FakeFastMCP
    mcp_module.server = server_module
    server_module.fastmcp = fastmcp_module
    monkeypatch.setitem(sys.modules, "mcp", mcp_module)
    monkeypatch.setitem(sys.modules, "mcp.server", server_module)
    monkeypatch.setitem(sys.modules, "mcp.server.fastmcp", fastmcp_module)

    mcp_server.run_stdio(store, namespace="demo")
    tools = FakeFastMCP.last_instance.tools
    budgeted = tools["contextgraph_context"](
        task="",
        start_node_id="doc:root",
        max_context_bytes=1000,
        include_omitted_node_ids=True,
    )
    created_at = store.get_node("demo", "doc:root")["created_at"]
    timed = json.loads(tools["contextgraph_context"](
        task="", start_node_id="doc:root", at_ts=created_at
    ))
    traverse_result = json.loads(
        tools["contextgraph_traverse"]("doc:root")
    )
    payload = json.loads(budgeted)

    encoded_bytes = len(budgeted.encode("utf-8"))
    assert encoded_bytes == payload["context_budget"]["serialized_bytes"]
    assert payload["context_budget"]["serialized_bytes"] <= 1000
    assert payload["context_budget"]["omitted_node_ids"] == []
    assert traverse_result["nodes"]
    assert timed["at_ts"] == created_at
    assert timed["nodes"][0]["node"]["id"] == "doc:root"


def test_stdio_mcp_feedback_tool_records_task_rating(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from acg import mcp_server
    from acg.feedback import task_fingerprint

    store = GraphStore(tmp_path / "mcp-feedback.db")
    store.init_schema()
    store.restore_node_snapshot({
        "namespace": "demo", "id": "memory:deploy", "kind": "memory",
        "label": "deploy service safely", "props": {},
        "created_at": "2025-01-01T00:00:00Z",
    })

    class FakeFastMCP:
        last_instance = None

        def __init__(self, _name: str) -> None:
            self.tools = {}
            type(self).last_instance = self

        def tool(self):
            def register(function):
                self.tools[function.__name__] = function
                return function

            return register

        def run(self, *, transport: str) -> None:
            assert transport == "stdio"

    mcp_module = ModuleType("mcp")
    server_module = ModuleType("mcp.server")
    fastmcp_module = ModuleType("mcp.server.fastmcp")
    fastmcp_module.FastMCP = FakeFastMCP
    mcp_module.server = server_module
    server_module.fastmcp = fastmcp_module
    monkeypatch.setitem(sys.modules, "mcp", mcp_module)
    monkeypatch.setitem(sys.modules, "mcp.server", server_module)
    monkeypatch.setitem(sys.modules, "mcp.server.fastmcp", fastmcp_module)

    mcp_server.run_stdio(store, namespace="demo")
    tools = FakeFastMCP.last_instance.tools
    result = json.loads(tools["contextgraph_feedback"](
        "deploy service safely", "memory:deploy", "run-1", "helpful"
    ))
    context = json.loads(tools["contextgraph_context"](
        "deploy service safely", use_feedback=True
    ))

    assert result == {"node_id": "memory:deploy", "status": "ok"}
    assert context["nodes"][0]["scores"]["feedback_total"] == 1
    assert store.context_feedback_counts(
        "demo", task_fingerprint("deploy service safely")
    )["memory:deploy"]["helpful"] == 1
