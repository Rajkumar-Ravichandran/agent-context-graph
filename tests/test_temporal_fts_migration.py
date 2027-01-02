from __future__ import annotations

import sqlite3
from pathlib import Path

from acg.store import GraphStore


def test_schema_v3_migration_indexes_existing_revisions(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "schema-v3.db")
    store.init_schema()
    store.restore_node_snapshot({
        "namespace": "demo",
        "id": "memory:migration",
        "kind": "memory",
        "label": "current release location",
        "props": {},
        "created_at": "2024-01-01T00:00:00Z",
    })
    store.restore_revision_snapshot({
        "namespace": "demo",
        "node_id": "memory:migration",
        "kind": "memory",
        "label": "legacy deployment region",
        "props": {},
        "valid_from": None,
        "valid_to": None,
        "revision_ts": "2025-01-01T00:00:00Z",
    })
    with sqlite3.connect(store.db_path) as conn:
        conn.execute("DROP TABLE node_revisions_fts")
        conn.execute(
            "UPDATE acg_meta SET value = '3' WHERE key = 'schema_version'"
        )

    store.init_schema()

    hits = store.search_fts_as_of(
        "demo",
        "legacy deployment region",
        "2024-06-01T00:00:00Z",
    )
    assert len(hits) == 1
    assert hits[0]["node"]["label"] == "legacy deployment region"


def test_schema_v4_migration_adds_edge_revision_storage_without_data_loss(
    tmp_path: Path,
) -> None:
    store = GraphStore(tmp_path / "schema-v4.db")
    store.init_schema()
    store.restore_node_snapshot({
        "namespace": "demo", "id": "entity:a", "kind": "entity",
        "label": "a", "props": {}, "created_at": "2024-01-01T00:00:00Z",
    })
    store.restore_node_snapshot({
        "namespace": "demo", "id": "entity:b", "kind": "entity",
        "label": "b", "props": {}, "created_at": "2024-01-01T00:00:00Z",
    })
    store.restore_edge_snapshot({
        "namespace": "demo", "id": "edge:ab", "src_id": "entity:a",
        "dst_id": "entity:b", "rel_type": "CALLS", "props": {"weight": 2},
        "created_at": "2024-01-01T00:00:00Z",
    })
    with sqlite3.connect(store.db_path) as conn:
        conn.execute("DROP TABLE edge_revisions")
        conn.execute("ALTER TABLE edges DROP COLUMN valid_from")
        conn.execute("ALTER TABLE edges DROP COLUMN valid_to")
        conn.execute(
            "UPDATE acg_meta SET value = '4' WHERE key = 'schema_version'"
        )

    store.init_schema()

    edge = store.get_edge("demo", "edge:ab")
    assert edge is not None
    assert edge["props"] == {"weight": 2}
    assert edge["valid_from"] is None and edge["valid_to"] is None
    with sqlite3.connect(store.db_path) as conn:
        version = conn.execute(
            "SELECT value FROM acg_meta WHERE key = 'schema_version'"
        ).fetchone()[0]
        columns = {row[1] for row in conn.execute("PRAGMA table_info(edges)")}
        edge_revision_table = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='edge_revisions'"
        ).fetchone()
    assert version == "6"
    assert {"valid_from", "valid_to"} <= columns
    assert edge_revision_table is not None
