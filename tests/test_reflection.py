from __future__ import annotations

import json

import pytest

from acg.cli import main
from acg.reflection import reflect_on_observation
from acg.store import GraphStore


def _node(node_id: str, kind: str, label: str, *, namespace: str = "demo") -> dict:
    return {
        "id": node_id,
        "namespace": namespace,
        "kind": kind,
        "label": label,
        "props": {},
        "valid_from": None,
        "valid_to": None,
        "created_at": "2025-01-01T00:00:00Z",
    }


def _edge(
    edge_id: str,
    source: str,
    destination: str,
    relation: str,
    *,
    namespace: str = "demo",
    valid_from: str | None = None,
    valid_to: str | None = None,
) -> dict:
    return {
        "id": edge_id,
        "namespace": namespace,
        "src_id": source,
        "dst_id": destination,
        "rel_type": relation,
        "props": {},
        "valid_from": valid_from,
        "valid_to": valid_to,
    }


def _store(tmp_path) -> GraphStore:
    store = GraphStore(tmp_path / "reflection.db")
    store.init_schema()
    return store


def test_reflection_reports_unique_support_and_contradiction_nodes(tmp_path) -> None:
    store = _store(tmp_path)
    for node in (
        _node("memory:claim", "memory", "Cache refresh reduced stale reads"),
        _node("trace:deploy-a", "trace", "Stale-read rate fell after deployment"),
        _node("trace:deploy-b", "trace", "The second rollout had the same result"),
        _node("trace:incident", "trace", "Stale reads continued during one region outage"),
        _node("memory:other", "memory", "Unrelated memory"),
    ):
        store.restore_node_snapshot(node)
    for edge in (
        _edge("edge:support-a", "memory:claim", "trace:deploy-a", "SUPPORTED_BY"),
        _edge("edge:support-a-copy", "memory:claim", "trace:deploy-a", "SUPPORTED_BY"),
        _edge("edge:support-b", "memory:claim", "trace:deploy-b", "SUPPORTED_BY"),
        _edge("edge:contradiction", "memory:claim", "trace:incident", "CONTRADICTED_BY"),
        _edge("edge:incoming", "memory:other", "memory:claim", "SUPPORTED_BY"),
    ):
        store.restore_edge_snapshot(edge)

    result = reflect_on_observation(
        store, namespace="demo", observation_id="memory:claim"
    )

    assert result["status"] == "contested"
    assert result["counts"] == {
        "supporting_evidence_nodes": 2,
        "contradicting_evidence_nodes": 1,
        "distinct_evidence_nodes": 3,
    }
    assert result["supporting_evidence"][0]["edge_ids"] == [
        "edge:support-a",
        "edge:support-a-copy",
    ]
    assert result["supporting_evidence"][0]["edge_periods"] == [
        {"edge_id": "edge:support-a", "valid_from": None, "valid_to": None},
        {"edge_id": "edge:support-a-copy", "valid_from": None, "valid_to": None},
    ]
    assert "confidence" not in result
    assert "do not score evidence" in result["interpretation"]
    json.dumps(result, allow_nan=False)


def test_reflection_is_namespace_scoped_and_unsubstantiated_without_edges(tmp_path) -> None:
    store = _store(tmp_path)
    store.restore_node_snapshot(_node("memory:claim", "memory", "A claim"))
    store.restore_node_snapshot(
        _node("memory:claim", "memory", "Other namespace claim", namespace="other")
    )
    store.restore_node_snapshot(
        _node("trace:elsewhere", "trace", "Evidence in another namespace", namespace="other")
    )
    store.restore_edge_snapshot(
        _edge(
            "edge:elsewhere",
            "memory:claim",
            "trace:elsewhere",
            "SUPPORTED_BY",
            namespace="other",
        )
    )

    result = reflect_on_observation(
        store, namespace="demo", observation_id="memory:claim"
    )

    assert result["status"] == "unsubstantiated"
    assert result["supporting_evidence"] == []
    assert result["contradicting_evidence"] == []


def test_reflection_uses_point_in_time_edges(tmp_path) -> None:
    store = _store(tmp_path)
    for node in (
        _node("knowledge:claim", "knowledge", "Retry policy prevents duplicate writes"),
        _node("trace:old", "trace", "An older supporting deployment"),
        _node("trace:new", "trace", "A later counterexample"),
    ):
        store.restore_node_snapshot(node)
    store.restore_edge_snapshot(
        _edge(
            "edge:old-support",
            "knowledge:claim",
            "trace:old",
            "SUPPORTED_BY",
            valid_from="2026-01-01T00:00:00Z",
            valid_to="2026-02-01T00:00:00Z",
        )
    )
    store.restore_edge_snapshot(
        _edge(
            "edge:new-contradiction",
            "knowledge:claim",
            "trace:new",
            "CONTRADICTED_BY",
            valid_from="2026-02-01T00:00:00Z",
        )
    )

    earlier = reflect_on_observation(
        store,
        namespace="demo",
        observation_id="knowledge:claim",
        at_ts="2026-01-15T00:00:00Z",
    )
    later = reflect_on_observation(
        store,
        namespace="demo",
        observation_id="knowledge:claim",
        at_ts="2026-02-15T00:00:00Z",
    )

    assert earlier["status"] == "support_recorded"
    assert [row["evidence_id"] for row in earlier["supporting_evidence"]] == ["trace:old"]
    assert later["status"] == "contradiction_recorded"
    assert [row["evidence_id"] for row in later["contradicting_evidence"]] == ["trace:new"]


def test_reflection_rejects_missing_or_non_memory_nodes(tmp_path) -> None:
    store = _store(tmp_path)
    store.restore_node_snapshot(_node("decision:one", "decision", "A decision"))

    with pytest.raises(ValueError, match="unknown observation"):
        reflect_on_observation(store, namespace="demo", observation_id="memory:missing")
    with pytest.raises(ValueError, match="kind 'memory' or 'knowledge'"):
        reflect_on_observation(store, namespace="demo", observation_id="decision:one")


def test_reflect_cli_emits_json_report(tmp_path, capsys) -> None:
    store = _store(tmp_path)
    store.restore_node_snapshot(_node("memory:claim", "memory", "A claim"))
    store.restore_node_snapshot(_node("trace:one", "trace", "A supporting observation"))
    store.restore_edge_snapshot(
        _edge("edge:one", "memory:claim", "trace:one", "SUPPORTED_BY")
    )

    code = main(
        [
            "reflect",
            "--db",
            str(store.db_path),
            "--namespace",
            "demo",
            "--id",
            "memory:claim",
        ]
    )
    result = json.loads(capsys.readouterr().out)

    assert code == 0
    assert result["status"] == "support_recorded"
    assert result["supporting_evidence"][0]["evidence_id"] == "trace:one"
