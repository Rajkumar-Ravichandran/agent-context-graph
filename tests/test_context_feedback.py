from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from acg.context import build_context
from acg.export import import_bundle, write_bundle
from acg.feedback import task_fingerprint
from acg.store import GraphStore


def _seed(store: GraphStore) -> None:
    for node_id in ("memory:good", "memory:bad"):
        store.restore_node_snapshot({
            "namespace": "demo",
            "id": node_id,
            "kind": "memory",
            "label": "deploy service safely",
            "props": {},
            "created_at": "2026-01-01T00:00:00Z",
        })


def test_feedback_changes_opt_in_task_ranking_and_session_upsert(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "feedback.db")
    store.init_schema()
    _seed(store)
    task = "Deploy   Service Safely"
    store.record_context_feedback(
        namespace="demo", task_key=task_fingerprint(task), node_id="memory:bad",
        session_id="run-1", helpful=False,
    )
    store.record_context_feedback(
        namespace="demo", task_key=task_fingerprint(task), node_id="memory:good",
        session_id="run-1", helpful=True,
    )
    store.record_context_feedback(
        namespace="demo", task_key=task_fingerprint(task), node_id="memory:bad",
        session_id="run-1", helpful=True,
    )

    default = build_context(store, namespace="demo", task=task)
    ranked = build_context(store, namespace="demo", task=task, use_feedback=True)

    assert default["nodes"][0]["scores"]["combined"] == default["nodes"][1]["scores"]["combined"]
    assert ranked["nodes"][0]["node"]["id"] == "memory:good"
    assert ranked["nodes"][1]["scores"]["feedback_total"] == 1
    assert ranked["nodes"][1]["scores"]["feedback_helpful"] == 1
    assert "use_feedback" not in default


def test_feedback_is_namespace_and_task_scoped(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "scope.db")
    store.init_schema()
    _seed(store)
    store.record_context_feedback(
        namespace="demo", task_key=task_fingerprint("deploy service safely"),
        node_id="memory:bad", session_id="run-1", helpful=False,
    )

    other_task = build_context(store, namespace="demo", task="deploy service safely now", use_feedback=True)
    assert all(row["scores"]["feedback_total"] == 0 for row in other_task["nodes"])


def test_feedback_rejects_non_memory_nodes(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "non-memory.db")
    store.init_schema()
    store.restore_node_snapshot({
        "namespace": "demo", "id": "doc:deploy", "kind": "document",
        "label": "deploy service safely", "props": {},
        "created_at": "2026-01-01T00:00:00Z",
    })

    with pytest.raises(ValueError, match="only rate memory nodes"):
        store.record_context_feedback(
            namespace="demo", task_key=task_fingerprint("deploy service safely"),
            node_id="doc:deploy", session_id="run-1", helpful=True,
        )


def test_feedback_ranking_rejects_historical_context(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "historical.db")
    store.init_schema()
    _seed(store)

    with pytest.raises(ValueError, match="feedback ranking requires a task and current context"):
        build_context(
            store, namespace="demo", task="deploy service safely",
            at_ts="2026-01-02T00:00:00Z", use_feedback=True,
        )


def test_feedback_survives_bundle_roundtrip(tmp_path: Path) -> None:
    source = GraphStore(tmp_path / "source.db")
    source.init_schema()
    _seed(source)
    source.record_context_feedback(
        namespace="demo", task_key=task_fingerprint("deploy service safely"),
        node_id="memory:good", session_id="run-1", helpful=True,
    )
    bundle = tmp_path / "bundle"
    write_bundle(source, "demo", bundle)

    target = GraphStore(tmp_path / "target.db")
    target.init_schema()
    result = import_bundle(target, bundle)
    assert result["feedback"] == 1
    assert build_context(
        target, namespace="demo", task="deploy service safely", use_feedback=True
    )["nodes"][0]["scores"]["feedback_total"] == 1


def test_schema_v5_migrates_feedback_table(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "migration.db")
    store.init_schema()
    with sqlite3.connect(store.db_path) as conn:
        conn.execute("DROP TABLE context_feedback")
        conn.execute("UPDATE acg_meta SET value = '5' WHERE key = 'schema_version'")

    store.init_schema()

    with sqlite3.connect(store.db_path) as conn:
        version = conn.execute(
            "SELECT value FROM acg_meta WHERE key = 'schema_version'"
        ).fetchone()[0]
        table = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='context_feedback'"
        ).fetchone()
    assert version == "6"
    assert table is not None
