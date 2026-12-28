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
