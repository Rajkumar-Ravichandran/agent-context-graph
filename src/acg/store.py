"""SQLite-backed graph store."""

from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class GraphStore:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        db_path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def _conn(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def init_schema(self) -> None:
        with self._conn() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS nodes (
                    id TEXT NOT NULL,
                    namespace TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    label TEXT NOT NULL,
                    props_json TEXT NOT NULL DEFAULT '{}',
                    valid_from TEXT,
                    valid_to TEXT,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (namespace, id)
                );
                CREATE INDEX IF NOT EXISTS idx_nodes_ns_kind ON nodes(namespace, kind);
                CREATE TABLE IF NOT EXISTS edges (
                    id TEXT NOT NULL,
                    namespace TEXT NOT NULL,
                    src_id TEXT NOT NULL,
                    dst_id TEXT NOT NULL,
                    rel_type TEXT NOT NULL,
                    props_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (namespace, id),
                    FOREIGN KEY (namespace, src_id) REFERENCES nodes(namespace, id),
                    FOREIGN KEY (namespace, dst_id) REFERENCES nodes(namespace, id)
                );
                CREATE INDEX IF NOT EXISTS idx_edges_ns_src ON edges(namespace, src_id);
                CREATE INDEX IF NOT EXISTS idx_edges_ns_dst ON edges(namespace, dst_id);
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    namespace TEXT NOT NULL,
                    entity_id TEXT NOT NULL,
                    change_type TEXT NOT NULL,
                    what_changed TEXT NOT NULL,
                    when_ts TEXT NOT NULL,
                    why_text TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_events_ns_entity ON events(namespace, entity_id);
            """)

    def upsert_node(
        self,
        node: dict[str, Any],
        *,
        why: str = "ingest",
        change_type: str = "upsert",
    ) -> None:
        created = _utc_now()
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO nodes (id, namespace, kind, label, props_json,
                    valid_from, valid_to, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(namespace, id) DO UPDATE SET
                    kind = excluded.kind,
                    label = excluded.label,
                    props_json = excluded.props_json,
                    valid_from = excluded.valid_from,
                    valid_to = excluded.valid_to
                """,
                (
                    node["id"],
                    node["namespace"],
                    node["kind"],
                    node["label"],
                    json.dumps(node.get("props", {}), sort_keys=True),
                    node.get("valid_from"),
                    node.get("valid_to"),
                    created,
                ),
            )
            conn.execute(
                """
                INSERT INTO events (namespace, entity_id, change_type,
                    what_changed, when_ts, why_text)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    node["namespace"],
                    node["id"],
                    change_type,
                    f"node:{node['kind']}:{node['label'][:120]}",
                    created,
                    why,
                ),
            )

    def upsert_edge(self, edge: dict[str, Any], *, why: str = "ingest") -> None:
        created = _utc_now()
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO edges (id, namespace, src_id, dst_id, rel_type,
                    props_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(namespace, id) DO UPDATE SET
                    src_id = excluded.src_id,
                    dst_id = excluded.dst_id,
                    rel_type = excluded.rel_type,
                    props_json = excluded.props_json
                """,
                (
                    edge["id"],
                    edge["namespace"],
                    edge["src_id"],
                    edge["dst_id"],
                    edge["rel_type"],
                    json.dumps(edge.get("props", {}), sort_keys=True),
                    created,
                ),
            )
            conn.execute(
                """
                INSERT INTO events (namespace, entity_id, change_type,
                    what_changed, when_ts, why_text)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    edge["namespace"],
                    edge["id"],
                    "edge_upsert",
                    f"edge:{edge['rel_type']}:{edge['src_id']}->{edge['dst_id']}",
                    created,
                    why,
                ),
            )

    def get_node(self, namespace: str, node_id: str) -> dict[str, Any] | None:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM nodes WHERE namespace = ? AND id = ?",
                (namespace, node_id),
            ).fetchone()
        return _node_row(row) if row else None

    def incident_edges(self, namespace: str, node_id: str) -> list[dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute(
                """
                SELECT * FROM edges WHERE namespace = ? AND (src_id = ? OR dst_id = ?)
                """,
                (namespace, node_id, node_id),
            ).fetchall()
        return [_edge_row(r) for r in rows]

    def search_keyword(
        self,
        namespace: str,
        query: str,
        *,
        kind: str | None = None,
        limit: int = 24,
    ) -> list[dict[str, Any]]:
        pattern = f"%{query}%"
        sql = """
            SELECT * FROM nodes WHERE namespace = ?
              AND (label LIKE ? OR props_json LIKE ?)
        """
        params: list[Any] = [namespace, pattern, pattern]
        if kind:
            sql += " AND kind = ?"
            params.append(kind)
        sql += " ORDER BY label LIMIT ?"
        params.append(limit)
        with self._conn() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [_node_row(r) for r in rows]

    def neighbors(
        self,
        namespace: str,
        node_id: str,
        *,
        rel_types: frozenset[str] | None = None,
    ) -> list[tuple[dict[str, Any], dict[str, Any]]]:
        """Return (edge, other_node) pairs from node_id."""
        out: list[tuple[dict[str, Any], dict[str, Any]]] = []
        with self._conn() as conn:
            edges = conn.execute(
                "SELECT * FROM edges WHERE namespace = ? AND src_id = ?",
                (namespace, node_id),
            ).fetchall()
            for erow in edges:
                edge = _edge_row(erow)
                if rel_types and edge["rel_type"] not in rel_types:
                    continue
                nrow = conn.execute(
                    "SELECT * FROM nodes WHERE namespace = ? AND id = ?",
                    (namespace, edge["dst_id"]),
                ).fetchone()
                if nrow:
                    out.append((edge, _node_row(nrow)))
            edges_in = conn.execute(
                "SELECT * FROM edges WHERE namespace = ? AND dst_id = ?",
                (namespace, node_id),
            ).fetchall()
            for erow in edges_in:
                edge = _edge_row(erow)
                if rel_types and edge["rel_type"] not in rel_types:
                    continue
                nrow = conn.execute(
                    "SELECT * FROM nodes WHERE namespace = ? AND id = ?",
                    (namespace, edge["src_id"]),
                ).fetchone()
                if nrow:
                    out.append((edge, _node_row(nrow)))
        return out

    def dump_namespace(self, namespace: str) -> dict[str, list[dict[str, Any]]]:
        with self._conn() as conn:
            nodes = [_node_row(r) for r in conn.execute(
                "SELECT * FROM nodes WHERE namespace = ?", (namespace,)
            ).fetchall()]
            edges = [_edge_row(r) for r in conn.execute(
                "SELECT * FROM edges WHERE namespace = ?", (namespace,)
            ).fetchall()]
            events = [_event_row(r) for r in conn.execute(
                "SELECT * FROM events WHERE namespace = ?", (namespace,)
            ).fetchall()]
        return {"nodes": nodes, "edges": edges, "events": events}


def _node_row(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "namespace": row["namespace"],
        "kind": row["kind"],
        "label": row["label"],
        "props": json.loads(row["props_json"]),
        "valid_from": row["valid_from"],
        "valid_to": row["valid_to"],
        "created_at": row["created_at"],
    }


def _edge_row(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "namespace": row["namespace"],
        "src_id": row["src_id"],
        "dst_id": row["dst_id"],
        "rel_type": row["rel_type"],
        "props": json.loads(row["props_json"]),
        "created_at": row["created_at"],
    }


def _event_row(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "namespace": row["namespace"],
        "entity_id": row["entity_id"],
        "change_type": row["change_type"],
        "what_changed": row["what_changed"],
        "when_ts": row["when_ts"],
        "why_text": row["why_text"],
    }