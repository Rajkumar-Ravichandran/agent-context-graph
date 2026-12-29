from __future__ import annotations

import json
import sys
from pathlib import Path
from types import ModuleType
from typing import ClassVar

import pytest

import acg.store as store_module
from acg import mcp_server
from acg.cli import main
from acg.context import build_context
from acg.store import GraphStore


def _node(node_id: str, label: str, value: str, *, valid_to: str | None = None) -> dict:
    return {
        "namespace": "demo",
        "id": node_id,
        "kind": "memory",
        "label": label,
        "props": {"value": value},
        "valid_from": None,
        "valid_to": valid_to,
        "created_at": "2024-01-01T00:00:00Z",
    }


def test_context_at_timestamp_uses_revision_and_drops_expired_nodes(
    tmp_path: Path,
) -> None:
    store = GraphStore(tmp_path / "temporal-context.db")
    store.init_schema()
    store.restore_node_snapshot(_node(
        "memory:project",
        "Project atlas deploys in region south",
        "south",
    ))
    store.restore_revision_snapshot({
        "namespace": "demo",
        "node_id": "memory:project",
        "kind": "memory",
        "label": "Project atlas deploys in region north",
        "props": {"value": "north"},
        "valid_from": None,
        "valid_to": None,
        "revision_ts": "2025-01-01T00:00:00Z",
    })
    store.restore_revision_snapshot({
        "namespace": "demo",
        "node_id": "memory:project",
        "kind": "memory",
        "label": "Project atlas deploys in region central",
        "props": {"value": "central"},
        "valid_from": None,
        "valid_to": None,
        "revision_ts": "2026-01-01T00:00:00Z",
    })
    store.restore_node_snapshot(_node(
        "memory:stale-draft",
        "Old draft project atlas deploys in region north",
        "stale",
        valid_to="2025-01-01T00:00:00Z",
    ))
    future = _node(
        "memory:future",
        "Project atlas future central plan",
        "future",
    )
    future["created_at"] = "2026-01-01T00:00:00Z"
    store.restore_node_snapshot(future)
    existing = _node(
        "memory:existing",
        "Project atlas existing note",
        "existing",
    )
    store.restore_node_snapshot(existing)
    store.restore_edge_snapshot({
        "namespace": "demo",
        "id": "edge:future-plan",
        "src_id": "memory:project",
        "dst_id": "memory:future",
        "rel_type": "REFERENCES",
        "props": {},
        "created_at": "2026-01-01T00:00:00Z",
    })
    store.restore_edge_snapshot({
        "namespace": "demo",
        "id": "edge:future-link-to-existing-node",
        "src_id": "memory:project",
        "dst_id": "memory:existing",
        "rel_type": "REFERENCES",
        "props": {},
        "created_at": "2026-01-01T00:00:00Z",
    })

    payload = build_context(
        store,
        namespace="demo",
        task="project atlas region",
        at_ts="2025-06-01T00:00:00Z",
    )

    nodes = {row["node"]["id"]: row["node"] for row in payload["nodes"]}
    assert payload["at_ts"] == "2025-06-01T00:00:00Z"
    assert nodes["memory:project"]["props"]["value"] == "central"
    assert "memory:stale-draft" not in nodes
    assert "memory:future" not in nodes
    assert "memory:existing" not in nodes
    assert payload["edges"] == []


def test_context_at_timestamp_rejects_invalid_timestamp(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "invalid-temporal-context.db")
    store.init_schema()
    with pytest.raises(ValueError):
        build_context(store, namespace="demo", task="project", at_ts="not-a-time")
    with pytest.raises(ValueError, match="timezone"):
        build_context(store, namespace="demo", task="project", at_ts="2025-01-01")


def test_context_at_timestamp_rejects_historical_embeddings(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "historical-embedding.db")
    store.init_schema()
    with pytest.raises(ValueError, match="historical node revisions"):
        build_context(
            store,
            namespace="demo",
            task="project",
            use_embedding=True,
            at_ts="2025-01-01T00:00:00Z",
        )


def test_context_start_id_uses_historical_memory_scope(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "historical-scope.db")
    store.init_schema()
    current = _node("memory:scoped", "Project atlas current", "current")
    current["props"]["scope"] = {"domain": "current"}
    store.restore_node_snapshot(current)
    store.restore_revision_snapshot({
        "namespace": "demo",
        "node_id": "memory:scoped",
        "kind": "memory",
        "label": "Project atlas historical",
        "props": {
            "value": "historical",
            "scope": {"domain": "historical"},
        },
        "valid_from": None,
        "valid_to": None,
        "revision_ts": "2025-01-01T00:00:00Z",
    })

    payload = build_context(
        store,
        namespace="demo",
        task="",
        start_id="memory:scoped",
        memory_scope={"domain": "historical"},
        at_ts="2024-06-01T00:00:00Z",
    )

    assert payload["nodes"][0]["node"]["props"]["scope"] == {
        "domain": "historical"
    }


def test_context_start_id_absent_at_timestamp_is_rejected(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "future-start.db")
    store.init_schema()
    future = _node("memory:future", "Project atlas future", "future")
    future["created_at"] = "2026-01-01T00:00:00Z"
    store.restore_node_snapshot(future)

    with pytest.raises(ValueError, match="no seed nodes"):
        build_context(
            store,
            namespace="demo",
            task="",
            start_id="memory:future",
            at_ts="2025-06-01T00:00:00Z",
        )


def test_mcp_context_tool_accepts_historical_timestamp(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = GraphStore(tmp_path / "mcp-temporal-context.db")
    store.init_schema()
    store.restore_node_snapshot(_node(
        "memory:project",
        "Project atlas deploys in region south",
        "south",
    ))
    store.restore_revision_snapshot({
        "namespace": "demo",
        "node_id": "memory:project",
        "kind": "memory",
        "label": "Project atlas deploys in region north",
        "props": {"value": "north"},
        "valid_from": None,
        "valid_to": None,
        "revision_ts": "2025-01-01T00:00:00Z",
    })
    store.restore_node_snapshot(_node("memory:owner", "project owner", "owner"))
    store.restore_edge_snapshot({
        "namespace": "demo",
        "id": "edge:project-owner",
        "src_id": "memory:project",
        "dst_id": "memory:owner",
        "rel_type": "OWNS",
        "props": {},
        "created_at": "2024-01-01T00:00:00Z",
    })

    class FakeFastMCP:
        tools: ClassVar[dict[str, object]] = {}

        def __init__(self, _name: str) -> None:
            self.tools = {}
            type(self).tools = self.tools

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
    payload = json.loads(FakeFastMCP.tools["contextgraph_context"](
        task="project atlas deploys in region north",
        at_ts="2024-06-01T00:00:00Z",
        deduplicate_exact=True,
    ))
    traversal = json.loads(FakeFastMCP.tools["contextgraph_traverse"](
        node_id="memory:project",
        max_depth=1,
        at_ts="2024-06-01T00:00:00Z",
    ))

    assert payload["at_ts"] == "2024-06-01T00:00:00Z"
    assert payload["deduplicated_node_ids"] == []
    assert payload["nodes"][0]["node"]["props"]["value"] == "north"
    assert traversal["edges"][0]["id"] == "edge:project-owner"


def test_temporal_search_stops_at_candidate_limit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = GraphStore(tmp_path / "temporal-search-limit.db")
    store.init_schema()
    for index in range(3):
        store.restore_node_snapshot(_node(
            f"memory:common-{index}",
            f"Common fact {index}",
            "common",
        ))
    monkeypatch.setattr(store_module, "_MAX_TEMPORAL_SEARCH_CANDIDATES", 2)

    with pytest.raises(ValueError, match="more than 2 nodes"):
        store.search_fts_as_of(
            "demo",
            "common",
            "2025-06-01T00:00:00Z",
        )


def test_context_cli_accepts_at_timestamp(tmp_path: Path, capsys) -> None:
    store = GraphStore(tmp_path / "cli-temporal-context.db")
    store.init_schema()
    store.restore_node_snapshot(_node(
        "memory:project",
        "Project atlas deploys in region south",
        "south",
    ))
    store.restore_revision_snapshot({
        "namespace": "demo",
        "node_id": "memory:project",
        "kind": "memory",
        "label": "Project atlas deploys in region north",
        "props": {"value": "north"},
        "valid_from": None,
        "valid_to": None,
        "revision_ts": "2025-01-01T00:00:00Z",
    })

    assert main([
        "context",
        "--db",
        str(store.db_path),
        "--namespace",
        "demo",
        "--task",
        "project atlas region",
        "--at-ts",
        "2025-06-01T00:00:00Z",
    ]) == 0
    payload = json.loads(capsys.readouterr().out)
    node = next(
        row["node"]
        for row in payload["nodes"]
        if row["node"]["id"] == "memory:project"
    )
    assert payload["at_ts"] == "2025-06-01T00:00:00Z"
    assert node["props"]["value"] == "south"
