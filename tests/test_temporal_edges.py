from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

from acg.cli import main
from acg.context import build_context
from acg.query import traverse
from acg.store import GraphStore


def _node(store: GraphStore, node_id: str, label: str) -> None:
    store.upsert_node({
        "id": node_id,
        "namespace": "demo",
        "kind": "entity",
        "label": label,
        "props": {},
    })


def test_edge_revisions_preserve_relationship_state_and_temporal_traversal(
    tmp_path: Path,
) -> None:
    store = GraphStore(tmp_path / "temporal-edges.db")
    store.init_schema()
    with patch(
        "acg.store._utc_now",
        side_effect=["2023-01-01T00:00:00+00:00"] * 3,
    ):
        _node(store, "entity:service", "service")
        _node(store, "entity:old-owner", "old owner")
        _node(store, "entity:new-owner", "new owner")
    initial = {
        "id": "edge:ownership",
        "namespace": "demo",
        "src_id": "entity:service",
        "dst_id": "entity:old-owner",
        "rel_type": "OWNS",
        "props": {"source": "registry-v1"},
        "valid_from": "2024-01-01T00:00:00Z",
        "valid_to": "2024-12-31T23:59:59Z",
    }
    changed = {
        **initial,
        "dst_id": "entity:new-owner",
        "props": {"source": "registry-v2"},
        "valid_from": "2025-01-01T00:00:00Z",
        "valid_to": None,
    }
    with patch(
        "acg.store._utc_now",
        side_effect=[
            "2024-02-01T00:00:00+00:00",
            "2025-02-01T00:00:00+00:00",
            "2026-02-01T00:00:00+00:00",
        ],
    ):
        store.upsert_edge(initial)
        store.upsert_edge(changed)
        store.upsert_edge(changed)

    revisions = store.list_edge_revisions("demo", "edge:ownership")
    assert len(revisions) == 1
    assert revisions[0]["dst_id"] == "entity:old-owner"
    assert revisions[0]["props"] == {"source": "registry-v1"}
    assert revisions[0]["valid_to"] == "2024-12-31T23:59:59Z"

    historical = store.get_edge_as_of(
        "demo", "edge:ownership", "2024-06-01T00:00:00Z"
    )
    current = store.get_edge_as_of(
        "demo", "edge:ownership", "2026-03-01T00:00:00Z"
    )
    assert historical is not None
    assert historical["dst_id"] == "entity:old-owner"
    assert current is not None
    assert current["dst_id"] == "entity:new-owner"

    old_graph = traverse(
        store,
        namespace="demo",
        start_id="entity:service",
        max_depth=1,
        at_ts="2024-06-01T00:00:00Z",
    )
    new_graph = traverse(
        store,
        namespace="demo",
        start_id="entity:service",
        max_depth=1,
        at_ts="2026-03-01T00:00:00Z",
    )
    assert {node["id"] for node in old_graph["nodes"]} == {
        "entity:service", "entity:old-owner"
    }
    assert old_graph["edges"][0]["dst_id"] == "entity:old-owner"
    assert {node["id"] for node in new_graph["nodes"]} == {
        "entity:service", "entity:new-owner"
    }
    assert new_graph["edges"][0]["dst_id"] == "entity:new-owner"
    old_context = build_context(
        store,
        namespace="demo",
        task="service",
        at_ts="2024-06-01T00:00:00Z",
    )
    assert old_context["edges"][0]["dst_id"] == "entity:old-owner"


def test_temporal_neighbors_hide_relationships_outside_validity_window(
    tmp_path: Path,
) -> None:
    store = GraphStore(tmp_path / "edge-validity.db")
    store.init_schema()
    with patch(
        "acg.store._utc_now",
        side_effect=["2023-01-01T00:00:00+00:00"] * 3,
    ):
        _node(store, "entity:service", "service")
        _node(store, "entity:owner", "owner")
        store.upsert_edge({
            "id": "edge:ownership",
            "namespace": "demo",
            "src_id": "entity:service",
            "dst_id": "entity:owner",
            "rel_type": "OWNS",
            "valid_from": "2025-01-01T00:00:00Z",
            "valid_to": "2025-12-31T23:59:59Z",
        })

    before = traverse(
        store,
        namespace="demo",
        start_id="entity:service",
        max_depth=1,
        at_ts="2024-12-31T23:59:59Z",
    )
    during = traverse(
        store,
        namespace="demo",
        start_id="entity:service",
        max_depth=1,
        at_ts="2025-06-01T00:00:00Z",
    )
    after = traverse(
        store,
        namespace="demo",
        start_id="entity:service",
        max_depth=1,
        at_ts="2026-01-01T00:00:00Z",
    )

    assert before["edges"] == []
    assert len(during["edges"]) == 1
    assert after["edges"] == []


def test_traverse_cli_accepts_historical_timestamp(tmp_path: Path, capsys) -> None:
    store = GraphStore(tmp_path / "edge-history-cli.db")
    store.init_schema()
    with patch(
        "acg.store._utc_now",
        side_effect=["2023-01-01T00:00:00+00:00"] * 2,
    ):
        _node(store, "entity:service", "service")
        _node(store, "entity:owner", "owner")
    store.upsert_edge({
        "id": "edge:owner",
        "namespace": "demo",
        "src_id": "entity:service",
        "dst_id": "entity:owner",
        "rel_type": "OWNS",
        "valid_from": "2025-01-01T00:00:00Z",
    })

    assert main([
        "traverse", "--db", str(store.db_path), "--namespace", "demo",
        "--from", "entity:service", "--depth", "1", "--at-ts",
        "2025-06-01T00:00:00Z",
    ]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert [edge["id"] for edge in payload["edges"]] == ["edge:owner"]
