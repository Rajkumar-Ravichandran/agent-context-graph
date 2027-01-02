"""Schema version and upgrades."""

from __future__ import annotations

import sqlite3

DB_SCHEMA_VERSION = 6


def _get_version(conn: sqlite3.Connection) -> int | None:
    try:
        row = conn.execute(
            "SELECT value FROM acg_meta WHERE key = 'schema_version'"
        ).fetchone()
    except sqlite3.OperationalError:
        return None
    if row is None:
        return None
    return int(row[0])


def ensure_schema(conn: sqlite3.Connection) -> None:
    has_nodes = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='nodes'"
    ).fetchone()
    version = _get_version(conn)
    if version is None and has_nodes:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS acg_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
        )
        conn.execute(
            "INSERT OR IGNORE INTO acg_meta (key, value) VALUES ('schema_version', '1')"
        )
        version = 1
    if version is None:
        _create_v2(conn)
        return
    while version is not None and version < DB_SCHEMA_VERSION:
        if version == 1:
            _upgrade_1_to_2(conn)
            version = 2
        elif version == 2:
            _upgrade_2_to_3(conn)
            version = 3
        elif version == 3:
            _upgrade_3_to_4(conn)
            version = 4
        elif version == 4:
            _upgrade_4_to_5(conn)
            version = 5
        elif version == 5:
            _upgrade_5_to_6(conn)
            version = 6
        else:
            raise RuntimeError(f"unsupported acg schema version {version}")
    _ensure_fts(conn)


def _create_v2(conn: sqlite3.Connection) -> None:
    conn.executescript("""
        CREATE TABLE acg_meta (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        INSERT INTO acg_meta (key, value) VALUES ('schema_version', '6');

        CREATE TABLE nodes (
            id TEXT NOT NULL,
            namespace TEXT NOT NULL,
            kind TEXT NOT NULL,
            label TEXT NOT NULL,
            props_json TEXT NOT NULL DEFAULT '{}',
            embedding_json TEXT,
            valid_from TEXT,
            valid_to TEXT,
            created_at TEXT NOT NULL,
            PRIMARY KEY (namespace, id)
        );
        CREATE INDEX idx_nodes_ns_kind ON nodes(namespace, kind);

        CREATE TABLE edges (
            id TEXT NOT NULL,
            namespace TEXT NOT NULL,
            src_id TEXT NOT NULL,
            dst_id TEXT NOT NULL,
            rel_type TEXT NOT NULL,
            props_json TEXT NOT NULL DEFAULT '{}',
            valid_from TEXT,
            valid_to TEXT,
            created_at TEXT NOT NULL,
            PRIMARY KEY (namespace, id),
            FOREIGN KEY (namespace, src_id) REFERENCES nodes(namespace, id),
            FOREIGN KEY (namespace, dst_id) REFERENCES nodes(namespace, id)
        );
        CREATE INDEX idx_edges_ns_src ON edges(namespace, src_id);
        CREATE INDEX idx_edges_ns_dst ON edges(namespace, dst_id);

        CREATE TABLE edge_revisions (
            revision_id INTEGER PRIMARY KEY AUTOINCREMENT,
            namespace TEXT NOT NULL,
            edge_id TEXT NOT NULL,
            src_id TEXT NOT NULL,
            dst_id TEXT NOT NULL,
            rel_type TEXT NOT NULL,
            props_json TEXT NOT NULL,
            valid_from TEXT,
            valid_to TEXT,
            revision_ts TEXT NOT NULL
        );
        CREATE INDEX idx_edge_revisions_ns_edge_ts
            ON edge_revisions(namespace, edge_id, revision_ts);

        CREATE TABLE events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            namespace TEXT NOT NULL,
            entity_id TEXT NOT NULL,
            change_type TEXT NOT NULL,
            what_changed TEXT NOT NULL,
            when_ts TEXT NOT NULL,
            why_text TEXT NOT NULL,
            detail_json TEXT
        );
        CREATE INDEX idx_events_ns_entity ON events(namespace, entity_id);

        CREATE TABLE node_revisions (
            revision_id INTEGER PRIMARY KEY AUTOINCREMENT,
            namespace TEXT NOT NULL,
            node_id TEXT NOT NULL,
            kind TEXT NOT NULL,
            label TEXT NOT NULL,
            props_json TEXT NOT NULL,
            valid_from TEXT,
            valid_to TEXT,
            revision_ts TEXT NOT NULL
        );
        CREATE INDEX idx_revisions_ns_node_ts
            ON node_revisions(namespace, node_id, revision_ts);

        CREATE TABLE IF NOT EXISTS context_feedback (
            namespace TEXT NOT NULL,
            task_key TEXT NOT NULL,
            node_id TEXT NOT NULL,
            session_id TEXT NOT NULL,
            helpful INTEGER NOT NULL CHECK (helpful IN (0, 1)),
            created_at TEXT NOT NULL,
            PRIMARY KEY (namespace, task_key, node_id, session_id),
            FOREIGN KEY (namespace, node_id) REFERENCES nodes(namespace, id)
                ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_context_feedback_lookup
            ON context_feedback(namespace, task_key, node_id);
    """)
    _ensure_fts(conn)
    _rebuild_fts_from_nodes(conn)
    _rebuild_fts_from_revisions(conn)


def _upgrade_1_to_2(conn: sqlite3.Connection) -> None:
    conn.execute(
        "CREATE TABLE IF NOT EXISTS acg_meta (key TEXT PRIMARY KEY, value TEXT NOT NULL)"
    )
    cols = {row[1] for row in conn.execute("PRAGMA table_info(events)").fetchall()}
    if "detail_json" not in cols:
        conn.execute("ALTER TABLE events ADD COLUMN detail_json TEXT")
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS node_revisions (
            revision_id INTEGER PRIMARY KEY AUTOINCREMENT,
            namespace TEXT NOT NULL,
            node_id TEXT NOT NULL,
            kind TEXT NOT NULL,
            label TEXT NOT NULL,
            props_json TEXT NOT NULL,
            valid_from TEXT,
            valid_to TEXT,
            revision_ts TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_revisions_ns_node_ts
            ON node_revisions(namespace, node_id, revision_ts);
    """)
    conn.execute(
        "INSERT INTO acg_meta (key, value) VALUES ('schema_version', '2') "
        "ON CONFLICT(key) DO UPDATE SET value = '2'"
    )
    _ensure_fts(conn)
    _rebuild_fts_from_nodes(conn)


def _upgrade_2_to_3(conn: sqlite3.Connection) -> None:
    cols = {row[1] for row in conn.execute("PRAGMA table_info(nodes)").fetchall()}
    if "embedding_json" not in cols:
        conn.execute("ALTER TABLE nodes ADD COLUMN embedding_json TEXT")
    conn.execute(
        "INSERT INTO acg_meta (key, value) VALUES ('schema_version', '3') "
        "ON CONFLICT(key) DO UPDATE SET value = '3'"
    )


def _upgrade_3_to_4(conn: sqlite3.Connection) -> None:
    _ensure_fts(conn)
    _rebuild_fts_from_revisions(conn)
    conn.execute(
        "INSERT INTO acg_meta (key, value) VALUES ('schema_version', '4') "
        "ON CONFLICT(key) DO UPDATE SET value = '4'"
    )


def _upgrade_4_to_5(conn: sqlite3.Connection) -> None:
    cols = {row[1] for row in conn.execute("PRAGMA table_info(edges)").fetchall()}
    if "valid_from" not in cols:
        conn.execute("ALTER TABLE edges ADD COLUMN valid_from TEXT")
    if "valid_to" not in cols:
        conn.execute("ALTER TABLE edges ADD COLUMN valid_to TEXT")
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS edge_revisions (
            revision_id INTEGER PRIMARY KEY AUTOINCREMENT,
            namespace TEXT NOT NULL,
            edge_id TEXT NOT NULL,
            src_id TEXT NOT NULL,
            dst_id TEXT NOT NULL,
            rel_type TEXT NOT NULL,
            props_json TEXT NOT NULL,
            valid_from TEXT,
            valid_to TEXT,
            revision_ts TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_edge_revisions_ns_edge_ts
            ON edge_revisions(namespace, edge_id, revision_ts);
    """)
    conn.execute(
        "INSERT INTO acg_meta (key, value) VALUES ('schema_version', '5') "
        "ON CONFLICT(key) DO UPDATE SET value = '5'"
    )


def _upgrade_5_to_6(conn: sqlite3.Connection) -> None:
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS context_feedback (
            namespace TEXT NOT NULL,
            task_key TEXT NOT NULL,
            node_id TEXT NOT NULL,
            session_id TEXT NOT NULL,
            helpful INTEGER NOT NULL CHECK (helpful IN (0, 1)),
            created_at TEXT NOT NULL,
            PRIMARY KEY (namespace, task_key, node_id, session_id),
            FOREIGN KEY (namespace, node_id) REFERENCES nodes(namespace, id)
                ON DELETE CASCADE
        );
        CREATE INDEX IF NOT EXISTS idx_context_feedback_lookup
            ON context_feedback(namespace, task_key, node_id);
        UPDATE acg_meta SET value = '6' WHERE key = 'schema_version';
    """)


def _ensure_fts(conn: sqlite3.Connection) -> None:
    conn.execute("""
        CREATE VIRTUAL TABLE IF NOT EXISTS nodes_fts USING fts5(
            label,
            props_text,
            namespace UNINDEXED,
            node_id UNINDEXED,
            tokenize = 'porter'
        );
    """)
    conn.execute("""
        CREATE VIRTUAL TABLE IF NOT EXISTS node_revisions_fts USING fts5(
            label,
            props_text,
            namespace UNINDEXED,
            node_id UNINDEXED,
            revision_id UNINDEXED,
            tokenize = 'porter'
        );
    """)


def _rebuild_fts_from_nodes(conn: sqlite3.Connection) -> None:
    conn.execute("DELETE FROM nodes_fts")
    rows = conn.execute("SELECT namespace, id, label, props_json FROM nodes").fetchall()
    for row in rows:
        conn.execute(
            "INSERT INTO nodes_fts (namespace, node_id, label, props_text) VALUES (?, ?, ?, ?)",
            (row[0], row[1], row[2], row[3]),
        )


def _rebuild_fts_from_revisions(conn: sqlite3.Connection) -> None:
    conn.execute("DELETE FROM node_revisions_fts")
    rows = conn.execute(
        "SELECT revision_id, namespace, node_id, label, props_json FROM node_revisions"
    ).fetchall()
    for row in rows:
        conn.execute(
            "INSERT INTO node_revisions_fts "
            "(rowid, namespace, node_id, revision_id, label, props_text) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (row[0], row[1], row[2], row[0], row[3], row[4]),
        )
