from __future__ import annotations

import json

from acg.cli import main
from acg.context import build_context
from acg.store import GraphStore


def _node(node_id: str, label: str, *, kind: str = "memory", value: str = "ready") -> dict:
    return {
        "namespace": "demo",
        "id": node_id,
        "kind": kind,
        "label": label,
        "props": {"value": value},
        "valid_from": None,
        "valid_to": None,
        "created_at": "2025-01-01T00:00:00Z",
    }


def test_exact_dedup_removes_only_duplicate_isolated_memory_nodes(tmp_path) -> None:
    store = GraphStore(tmp_path / "dedup.db")
    store.init_schema()
    label = "Payments service deployment status ready"
    for node_id in ("memory:copy-a", "memory:copy-b", "memory:linked"):
        store.restore_node_snapshot(_node(node_id, label))
    store.restore_node_snapshot(
        _node("memory:different", label, value="paused")
    )
    store.restore_node_snapshot(
        _node("service:payments", "Payments service", kind="service")
    )
    store.restore_edge_snapshot(
        {
            "namespace": "demo",
            "id": "edge:linked",
            "src_id": "memory:linked",
            "dst_id": "service:payments",
            "rel_type": "ABOUT",
            "props": {},
            "created_at": "2025-01-01T00:00:00Z",
        }
    )

    before = build_context(
        store,
        namespace="demo",
        task="Payments service deployment status ready",
        limit=20,
    )
    after = build_context(
        store,
        namespace="demo",
        task="Payments service deployment status ready",
        limit=20,
        deduplicate_exact=True,
    )

    before_ids = {row["node"]["id"] for row in before["nodes"]}
    after_ids = {row["node"]["id"] for row in after["nodes"]}
    assert {"memory:copy-a", "memory:copy-b", "memory:linked"} <= before_ids
    assert "memory:linked" in after_ids
    assert "service:payments" in after_ids
    assert "memory:different" in after_ids
    assert len(after_ids & {"memory:copy-a", "memory:copy-b"}) == 1
    assert len(after["deduplicated_node_ids"]) == 1
    assert set(after["deduplicated_node_ids"]) <= {"memory:copy-a", "memory:copy-b"}
    assert not (set(after["seeds"]) & set(after["deduplicated_node_ids"]))
    assert any(edge["id"] == "edge:linked" for edge in after["edges"])
    assert json.loads(json.dumps(after)) == after


def test_exact_dedup_preserves_explicit_start_node(tmp_path) -> None:
    store = GraphStore(tmp_path / "dedup-start.db")
    store.init_schema()
    label = "Payments deployment status ready"
    for node_id in ("memory:requested", "memory:other"):
        store.restore_node_snapshot(_node(node_id, label))

    payload = build_context(
        store,
        namespace="demo",
        task="Payments deployment status ready",
        start_id="memory:requested",
        limit=10,
        deduplicate_exact=True,
    )

    ids = {row["node"]["id"] for row in payload["nodes"]}
    assert "memory:requested" in ids
    assert "memory:other" in payload["deduplicated_node_ids"]


def test_exact_dedup_keeps_linked_memory_when_edge_type_is_filtered(tmp_path) -> None:
    store = GraphStore(tmp_path / "dedup-filtered-edge.db")
    store.init_schema()
    label = "Payments deployment status ready"
    for node_id in ("memory:copy-a", "memory:copy-b", "memory:linked"):
        store.restore_node_snapshot(_node(node_id, label))
    store.restore_node_snapshot(
        _node("service:payments", "Payments service", kind="service")
    )
    store.restore_edge_snapshot(
        {
            "namespace": "demo",
            "id": "edge:linked",
            "src_id": "memory:linked",
            "dst_id": "service:payments",
            "rel_type": "ABOUT",
            "props": {},
            "created_at": "2025-01-01T00:00:00Z",
        }
    )

    payload = build_context(
        store,
        namespace="demo",
        task=label,
        rel_types=["OWNS"],
        deduplicate_exact=True,
    )

    assert "memory:linked" not in payload["deduplicated_node_ids"]
    assert len(payload["deduplicated_node_ids"]) == 1


def test_cli_can_enable_exact_memory_dedup(tmp_path, capsys) -> None:
    store = GraphStore(tmp_path / "dedup-cli.db")
    store.init_schema()
    label = "Payments retry deployment status"
    for node_id in ("memory:copy-a", "memory:copy-b"):
        store.restore_node_snapshot(_node(node_id, label))

    result = main(
        [
            "context",
            "--db",
            str(store.db_path),
            "--namespace",
            "demo",
            "--task",
            label,
            "--deduplicate-exact",
        ]
    )

    payload = json.loads(capsys.readouterr().out)
    assert result == 0
    assert len(payload["nodes"]) == 1
    assert len(payload["deduplicated_node_ids"]) == 1
