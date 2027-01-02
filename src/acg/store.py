"""SQLite-backed graph store."""

from __future__ import annotations

import json
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from .diff_util import prop_diff
from .embedding_providers import get_provider
from .migrations import ensure_schema
from .temporal_util import node_valid_at, parse_ts


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


_MAX_PROPS_BYTES = 64_000
_MAX_TEMPORAL_SEARCH_CANDIDATES = 1_000


class GraphStore:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        db_path.parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def _conn(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path, timeout=30.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA busy_timeout = 30000")
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def init_schema(self) -> None:
        with self._conn() as conn:
            ensure_schema(conn)

    def upsert_node(
        self,
        node: dict[str, Any],
        *,
        why: str = "ingest",
        change_type: str = "upsert",
        record_revision: bool = True,
    ) -> None:
        props = node.get("props", {})
        props_bytes = len(json.dumps(props, sort_keys=True).encode("utf-8"))
        if props_bytes > _MAX_PROPS_BYTES:
            raise ValueError(f"node props exceed {_MAX_PROPS_BYTES} bytes")
        created = _utc_now()
        props_json = json.dumps(props, sort_keys=True)
        provider = get_provider()
        embedding_json = json.dumps({
            "model": provider.provider_id,
            "vector": provider.embed_node(node),
        })
        with self._conn() as conn:
            old = conn.execute(
                "SELECT * FROM nodes WHERE namespace = ? AND id = ?",
                (node["namespace"], node["id"]),
            ).fetchone()
            detail: dict[str, Any] | None = None
            if old and record_revision:
                old_props = json.loads(old["props_json"])
                if (
                    old["kind"] != node["kind"]
                    or old["label"] != node["label"]
                    or old_props != props
                    or old["valid_from"] != node.get("valid_from")
                    or old["valid_to"] != node.get("valid_to")
                ):
                    detail = {
                        "kind": {"from": old["kind"], "to": node["kind"]}
                        if old["kind"] != node["kind"]
                        else None,
                        "label": {"from": old["label"], "to": node["label"]}
                        if old["label"] != node["label"]
                        else None,
                        "props": prop_diff(old_props, props),
                    }
                    detail = {k: v for k, v in detail.items() if v}
                    revision_cursor = conn.execute(
                        """
                        INSERT INTO node_revisions (
                            namespace, node_id, kind, label, props_json,
                            valid_from, valid_to, revision_ts
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            old["namespace"],
                            old["id"],
                            old["kind"],
                            old["label"],
                            old["props_json"],
                            old["valid_from"],
                            old["valid_to"],
                            created,
                        ),
                    )
                    _index_revision_conn(
                        conn,
                        revision_cursor.lastrowid,
                        old["namespace"],
                        old["id"],
                        old["label"],
                        old["props_json"],
                    )
            conn.execute(
                """
                INSERT INTO nodes (id, namespace, kind, label, props_json,
                    embedding_json, valid_from, valid_to, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(namespace, id) DO UPDATE SET
                    kind = excluded.kind,
                    label = excluded.label,
                    props_json = excluded.props_json,
                    embedding_json = excluded.embedding_json,
                    valid_from = excluded.valid_from,
                    valid_to = excluded.valid_to
                """,
                (
                    node["id"],
                    node["namespace"],
                    node["kind"],
                    node["label"],
                    props_json,
                    embedding_json,
                    node.get("valid_from"),
                    node.get("valid_to"),
                    created if not old else old["created_at"],
                ),
            )
            conn.execute(
                """
                INSERT INTO events (namespace, entity_id, change_type,
                    what_changed, when_ts, why_text, detail_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    node["namespace"],
                    node["id"],
                    change_type,
                    f"node:{node['kind']}:{node['label'][:120]}",
                    created,
                    why,
                    json.dumps(detail, sort_keys=True) if detail else None,
                ),
            )
            self._sync_fts_conn(conn, node["namespace"], node["id"], node["label"], props_json)

    def delete_node_fts(self, namespace: str, node_id: str) -> None:
        with self._conn() as conn:
            conn.execute(
                "DELETE FROM nodes_fts WHERE namespace = ? AND node_id = ?",
                (namespace, node_id),
            )

    def _sync_fts_conn(
        self,
        conn: sqlite3.Connection,
        namespace: str,
        node_id: str,
        label: str,
        props_json: str,
    ) -> None:
        conn.execute(
            "DELETE FROM nodes_fts WHERE namespace = ? AND node_id = ?",
            (namespace, node_id),
        )
        conn.execute(
            "INSERT INTO nodes_fts (namespace, node_id, label, props_text) VALUES (?, ?, ?, ?)",
            (namespace, node_id, label, props_json),
        )

    def upsert_edge(self, edge: dict[str, Any], *, why: str = "ingest") -> None:
        props = edge.get("props", {})
        props_json = json.dumps(props, sort_keys=True)
        if len(props_json.encode("utf-8")) > _MAX_PROPS_BYTES:
            raise ValueError(f"edge props exceed {_MAX_PROPS_BYTES} bytes")
        created = _utc_now()
        with self._conn() as conn:
            old = conn.execute(
                "SELECT * FROM edges WHERE namespace = ? AND id = ?",
                (edge["namespace"], edge["id"]),
            ).fetchone()
            detail: dict[str, Any] | None = None
            if old and (
                old["src_id"] != edge["src_id"]
                or old["dst_id"] != edge["dst_id"]
                or old["rel_type"] != edge["rel_type"]
                or old["props_json"] != props_json
                or old["valid_from"] != edge.get("valid_from")
                or old["valid_to"] != edge.get("valid_to")
            ):
                old_props = json.loads(old["props_json"])
                detail = {
                    "src_id": {"from": old["src_id"], "to": edge["src_id"]}
                    if old["src_id"] != edge["src_id"] else None,
                    "dst_id": {"from": old["dst_id"], "to": edge["dst_id"]}
                    if old["dst_id"] != edge["dst_id"] else None,
                    "rel_type": {"from": old["rel_type"], "to": edge["rel_type"]}
                    if old["rel_type"] != edge["rel_type"] else None,
                    "props": prop_diff(old_props, props),
                    "valid_from": {"from": old["valid_from"], "to": edge.get("valid_from")}
                    if old["valid_from"] != edge.get("valid_from") else None,
                    "valid_to": {"from": old["valid_to"], "to": edge.get("valid_to")}
                    if old["valid_to"] != edge.get("valid_to") else None,
                }
                detail = {key: value for key, value in detail.items() if value}
                conn.execute(
                    """
                    INSERT INTO edge_revisions (
                        namespace, edge_id, src_id, dst_id, rel_type,
                        props_json, valid_from, valid_to, revision_ts
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        old["namespace"], old["id"], old["src_id"], old["dst_id"],
                        old["rel_type"], old["props_json"], old["valid_from"],
                        old["valid_to"], created,
                    ),
                )
            conn.execute(
                """
                INSERT INTO edges (id, namespace, src_id, dst_id, rel_type,
                    props_json, valid_from, valid_to, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(namespace, id) DO UPDATE SET
                    src_id = excluded.src_id,
                    dst_id = excluded.dst_id,
                    rel_type = excluded.rel_type,
                    props_json = excluded.props_json,
                    valid_from = excluded.valid_from,
                    valid_to = excluded.valid_to
                """,
                (
                    edge["id"],
                    edge["namespace"],
                    edge["src_id"],
                    edge["dst_id"],
                    edge["rel_type"],
                    props_json,
                    edge.get("valid_from"),
                    edge.get("valid_to"),
                    created,
                ),
            )
            conn.execute(
                """
                    INSERT INTO events (namespace, entity_id, change_type,
                    what_changed, when_ts, why_text, detail_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    edge["namespace"],
                    edge["id"],
                    "edge_upsert",
                    f"edge:{edge['rel_type']}:{edge['src_id']}->{edge['dst_id']}",
                    created,
                    why,
                    json.dumps(detail, sort_keys=True) if detail else None,
                ),
            )

    def get_node(self, namespace: str, node_id: str) -> dict[str, Any] | None:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM nodes WHERE namespace = ? AND id = ?",
                (namespace, node_id),
            ).fetchone()
        return _node_row(row) if row else None

    def get_edge(self, namespace: str, edge_id: str) -> dict[str, Any] | None:
        with self._conn() as conn:
            row = conn.execute(
                "SELECT * FROM edges WHERE namespace = ? AND id = ?",
                (namespace, edge_id),
            ).fetchone()
        return _edge_row(row) if row else None

    def list_edge_revisions(
        self, namespace: str, edge_id: str
    ) -> list[dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute(
                """
                SELECT * FROM edge_revisions
                WHERE namespace = ? AND edge_id = ?
                ORDER BY revision_ts ASC, revision_id ASC
                """,
                (namespace, edge_id),
            ).fetchall()
        return [_edge_revision_row(row) for row in rows]

    def get_edge_as_of(
        self,
        namespace: str,
        edge_id: str,
        at_ts: str,
    ) -> dict[str, Any] | None:
        requested_at = parse_ts(at_ts)
        if requested_at.tzinfo is None or requested_at.utcoffset() is None:
            raise ValueError("at_ts must include a timezone")
        with self._conn() as conn:
            current_row = conn.execute(
                "SELECT * FROM edges WHERE namespace = ? AND id = ?",
                (namespace, edge_id),
            ).fetchone()
            if current_row is None:
                return None
            current = _edge_row(current_row)
            revision_rows = conn.execute(
                """
                SELECT * FROM edge_revisions
                WHERE namespace = ? AND edge_id = ?
                ORDER BY revision_id ASC
                """,
                (namespace, edge_id),
            ).fetchall()

        ordered_revisions = sorted(
            revision_rows,
            key=lambda row: (parse_ts(row["revision_ts"]), row["revision_id"]),
        )
        edge = current
        revisions_at_requested_time: list[sqlite3.Row] = []
        for revision_row in ordered_revisions:
            revision_ts = parse_ts(revision_row["revision_ts"])
            if revision_ts == requested_at:
                revisions_at_requested_time.append(revision_row)
                continue
            if revision_ts > requested_at:
                selected = (
                    revisions_at_requested_time[-1]
                    if revisions_at_requested_time
                    else revision_row
                )
                edge = _edge_revision_as_edge(selected)
                break
        else:
            if revisions_at_requested_time:
                edge = _edge_revision_as_edge(revisions_at_requested_time[-1])

        created_at = current.get("created_at")
        valid_from = edge.get("valid_from")
        if (
            created_at
            and requested_at < parse_ts(created_at)
            and (not valid_from or requested_at < parse_ts(valid_from))
        ):
            return None
        if node_valid_at(edge, at_ts):
            return edge
        return None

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
        memory_scope: dict[str, str] | None = None,
    ) -> list[dict[str, Any]]:
        hits = self.search_fts(
            namespace, query, kind=kind, limit=limit, memory_scope=memory_scope
        )
        if hits:
            return [h["node"] for h in hits]
        pattern = f"%{query}%"
        sql = """
            SELECT * FROM nodes WHERE namespace = ?
              AND (label LIKE ? OR props_json LIKE ?)
        """
        params: list[Any] = [namespace, pattern, pattern]
        if kind:
            sql += " AND kind = ?"
            params.append(kind)
        if memory_scope is not None:
            sql += " AND (kind != 'memory' OR json_extract(props_json, '$.scope') = ?)"
            params.append(json.dumps(memory_scope, sort_keys=True, separators=(",", ":")))
        sql += " ORDER BY label LIMIT ?"
        params.append(limit)
        with self._conn() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [_node_row(r) for r in rows]

    def search_fts(
        self,
        namespace: str,
        query: str,
        *,
        kind: str | None = None,
        limit: int = 24,
        memory_scope: dict[str, str] | None = None,
    ) -> list[dict[str, Any]]:
        fts_q = _fts_query(query)
        if not fts_q:
            return []
        sql = """
            SELECT f.node_id, bm25(nodes_fts) AS rank
            FROM nodes_fts f
            JOIN nodes n ON n.namespace = f.namespace AND n.id = f.node_id
            WHERE f.namespace = ? AND nodes_fts MATCH ?
        """
        params: list[Any] = [namespace, fts_q]
        if kind:
            sql += " AND n.kind = ?"
            params.append(kind)
        if memory_scope is not None:
            sql += " AND (n.kind != 'memory' OR json_extract(n.props_json, '$.scope') = ?)"
            params.append(json.dumps(memory_scope, sort_keys=True, separators=(",", ":")))
        sql += " ORDER BY rank LIMIT ?"
        params.append(limit)
        with self._conn() as conn:
            try:
                rows = conn.execute(sql, params).fetchall()
            except sqlite3.OperationalError:
                return []
            out: list[dict[str, Any]] = []
            for row in rows:
                nrow = conn.execute(
                    "SELECT * FROM nodes WHERE namespace = ? AND id = ?",
                    (namespace, row["node_id"]),
                ).fetchone()
                if not nrow:
                    continue
                node = _node_row(nrow)
                # bm25 lower is better in sqlite; invert for score in (0,1]
                rank = float(row["rank"])
                fts_score = 1.0 / (1.0 + abs(rank))
                snippet = node["label"]
                out.append({
                    "node": node,
                    "fts_score": round(fts_score, 6),
                    "snippet": snippet,
                })
                if len(out) >= limit:
                    break
            return out

    def search_fts_as_of(
        self,
        namespace: str,
        query: str,
        at_ts: str,
        *,
        kind: str | None = None,
        limit: int = 24,
        memory_scope: dict[str, str] | None = None,
    ) -> list[dict[str, Any]]:
        """Search the node version valid at at_ts, including historical labels."""
        fts_query = _fts_query(query)
        tokens = re.findall(r"[A-Za-z0-9_]+", query.casefold())[:12]
        if not tokens or not fts_query:
            return []
        candidate_limit = _MAX_TEMPORAL_SEARCH_CANDIDATES + 1
        current_hits = self.search_fts(
            namespace,
            query,
            kind=kind,
            limit=candidate_limit,
            memory_scope=memory_scope,
        )
        if len(current_hits) > _MAX_TEMPORAL_SEARCH_CANDIDATES:
            raise ValueError(
                "temporal search matched more than "
                f"{_MAX_TEMPORAL_SEARCH_CANDIDATES} nodes; use a more specific task"
            )
        with self._conn() as conn:
            revision_rows = conn.execute(
                """
                SELECT node_id, revision_id, bm25(node_revisions_fts) AS rank
                FROM node_revisions_fts
                WHERE namespace = ? AND node_revisions_fts MATCH ?
                ORDER BY rank
                LIMIT ?
                """,
                (namespace, fts_query, candidate_limit),
            ).fetchall()
        if len(revision_rows) > _MAX_TEMPORAL_SEARCH_CANDIDATES:
            raise ValueError(
                "temporal search matched more than "
                f"{_MAX_TEMPORAL_SEARCH_CANDIDATES} revisions; use a more specific task"
            )
        current_scores = {
            hit["node"]["id"]: hit["fts_score"] for hit in current_hits
        }
        revision_scores = {
            (row["node_id"], row["revision_id"]): 1.0 / (1.0 + abs(row["rank"]))
            for row in revision_rows
        }
        candidate_ids = set(current_scores)
        candidate_ids.update(node_id for node_id, _ in revision_scores)

        out: list[dict[str, Any]] = []
        for node_id in candidate_ids:
            node = self.get_node_as_of(namespace, node_id, at_ts)
            if node is None:
                continue
            revision_id = node.get("as_of_revision_id")
            fts_score = (
                revision_scores.get((node_id, revision_id))
                if revision_id is not None
                else current_scores.get(node_id)
            )
            if fts_score is None or (kind is not None and node["kind"] != kind):
                continue
            if (
                memory_scope is not None
                and node["kind"] == "memory"
                and node.get("props", {}).get("scope") != memory_scope
            ):
                continue
            out.append({
                "node": node,
                "fts_score": round(fts_score, 6),
                "snippet": node["label"],
            })
        out.sort(key=lambda hit: (-hit["fts_score"], hit["node"]["id"]))
        return out[:limit]

    def list_events(self, namespace: str, entity_id: str) -> list[dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute(
                """
                SELECT * FROM events WHERE namespace = ? AND entity_id = ?
                ORDER BY when_ts ASC, id ASC
                """,
                (namespace, entity_id),
            ).fetchall()
        return [_event_row(r) for r in rows]

    def list_revisions(self, namespace: str, node_id: str) -> list[dict[str, Any]]:
        with self._conn() as conn:
            rows = conn.execute(
                """
                SELECT * FROM node_revisions
                WHERE namespace = ? AND node_id = ?
                ORDER BY revision_ts ASC, revision_id ASC
                """,
                (namespace, node_id),
            ).fetchall()
        return [_revision_row(r) for r in rows]

    def get_node_as_of(
        self,
        namespace: str,
        node_id: str,
        at_ts: str,
    ) -> dict[str, Any] | None:
        requested_at = parse_ts(at_ts)
        with self._conn() as conn:
            current_row = conn.execute(
                "SELECT * FROM nodes WHERE namespace = ? AND id = ?",
                (namespace, node_id),
            ).fetchone()
            if current_row is None:
                return None
            current = _node_row(current_row)

            revision_rows = conn.execute(
                """
                SELECT * FROM node_revisions
                WHERE namespace = ? AND node_id = ?
                ORDER BY revision_id ASC
                """,
                (namespace, node_id),
            ).fetchall()

        # Revision rows store the previous node state at the time that state was
        # replaced. The first replacement at or after the requested time
        # identifies the historical state. After the last replacement, the
        # current node is authoritative. Parse timestamps in Python so UTC
        # offsets and `Z` input use chronological comparison instead of SQLite
        # text ordering.
        ordered_revisions = sorted(
            revision_rows,
            key=lambda row: (parse_ts(row["revision_ts"]), row["revision_id"]),
        )
        node = current
        revisions_at_requested_time: list[sqlite3.Row] = []
        for revision_row in ordered_revisions:
            revision = _revision_row(revision_row)
            revision_ts = parse_ts(revision["revision_ts"])
            if revision_ts == requested_at:
                revisions_at_requested_time.append(revision_row)
                continue
            if revision_ts > requested_at:
                selected_revision = (
                    revisions_at_requested_time[-1]
                    if revisions_at_requested_time
                    else revision_row
                )
                node = _revision_as_node(selected_revision)
                break
        else:
            if revisions_at_requested_time:
                node = _revision_as_node(revisions_at_requested_time[-1])
        created_at = current.get("created_at")
        valid_from = node.get("valid_from")
        if (
            created_at
            and requested_at < parse_ts(created_at)
            and (not valid_from or requested_at < parse_ts(valid_from))
        ):
            return None
        if node_valid_at(node, at_ts):
            return node
        return None

    def neighbors(
        self,
        namespace: str,
        node_id: str,
        *,
        rel_types: frozenset[str] | None = None,
        at_ts: str | None = None,
    ) -> list[tuple[dict[str, Any], dict[str, Any]]]:
        if at_ts is not None:
            return self._neighbors_as_of(
                namespace, node_id, at_ts, rel_types=rel_types
            )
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

    def _neighbors_as_of(
        self,
        namespace: str,
        node_id: str,
        at_ts: str,
        *,
        rel_types: frozenset[str] | None,
    ) -> list[tuple[dict[str, Any], dict[str, Any]]]:
        with self._conn() as conn:
            rows = conn.execute(
                """
                SELECT id FROM edges
                WHERE namespace = ? AND (src_id = ? OR dst_id = ?)
                UNION
                SELECT edge_id AS id FROM edge_revisions
                WHERE namespace = ? AND (src_id = ? OR dst_id = ?)
                """,
                (namespace, node_id, node_id, namespace, node_id, node_id),
            ).fetchall()
        out: list[tuple[dict[str, Any], dict[str, Any]]] = []
        for row in rows:
            edge = self.get_edge_as_of(namespace, row["id"], at_ts)
            if edge is None or node_id not in (edge["src_id"], edge["dst_id"]):
                continue
            if rel_types and edge["rel_type"] not in rel_types:
                continue
            other_id = edge["dst_id"] if edge["src_id"] == node_id else edge["src_id"]
            other = self.get_node_as_of(namespace, other_id, at_ts)
            if other is not None:
                out.append((edge, other))
        out.sort(key=lambda item: item[0]["id"])
        return out

    def restore_node_snapshot(self, node: dict[str, Any]) -> None:
        """Insert/update a node from a portable bundle row (no new events/revisions)."""
        props = node.get("props", {})
        props_json = json.dumps(props, sort_keys=True)
        if len(props_json.encode("utf-8")) > _MAX_PROPS_BYTES:
            raise ValueError(f"node props exceed {_MAX_PROPS_BYTES} bytes")
        embedding = node.get("embedding")
        if embedding is not None:
            embedding_json = json.dumps(embedding, sort_keys=True)
        else:
            provider = get_provider()
            embedding_json = json.dumps({
                "model": provider.provider_id,
                "vector": provider.embed_node(node),
            })
        created = node.get("created_at") or _utc_now()
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO nodes (id, namespace, kind, label, props_json,
                    embedding_json, valid_from, valid_to, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(namespace, id) DO UPDATE SET
                    kind = excluded.kind,
                    label = excluded.label,
                    props_json = excluded.props_json,
                    embedding_json = excluded.embedding_json,
                    valid_from = excluded.valid_from,
                    valid_to = excluded.valid_to,
                    created_at = excluded.created_at
                """,
                (
                    node["id"],
                    node["namespace"],
                    node["kind"],
                    node["label"],
                    props_json,
                    embedding_json,
                    node.get("valid_from"),
                    node.get("valid_to"),
                    created,
                ),
            )
            self._sync_fts_conn(conn, node["namespace"], node["id"], node["label"], props_json)

    def restore_edge_snapshot(self, edge: dict[str, Any]) -> None:
        props = edge.get("props", {})
        props_json = json.dumps(props, sort_keys=True)
        created = edge.get("created_at") or _utc_now()
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO edges (id, namespace, src_id, dst_id, rel_type,
                    props_json, valid_from, valid_to, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(namespace, id) DO UPDATE SET
                    src_id = excluded.src_id,
                    dst_id = excluded.dst_id,
                    rel_type = excluded.rel_type,
                    props_json = excluded.props_json,
                    valid_from = excluded.valid_from,
                    valid_to = excluded.valid_to,
                    created_at = excluded.created_at
                """,
                (
                    edge["id"],
                    edge["namespace"],
                    edge["src_id"],
                    edge["dst_id"],
                    edge["rel_type"],
                    props_json,
                    edge.get("valid_from"),
                    edge.get("valid_to"),
                    created,
                ),
            )

    def restore_edge_revision_snapshot(self, revision: dict[str, Any]) -> None:
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO edge_revisions (
                    namespace, edge_id, src_id, dst_id, rel_type,
                    props_json, valid_from, valid_to, revision_ts
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    revision["namespace"], revision["edge_id"], revision["src_id"],
                    revision["dst_id"], revision["rel_type"],
                    json.dumps(revision.get("props", {}), sort_keys=True),
                    revision.get("valid_from"), revision.get("valid_to"),
                    revision["revision_ts"],
                ),
            )

    def restore_event_snapshot(self, event: dict[str, Any]) -> None:
        detail = event.get("detail")
        with self._conn() as conn:
            conn.execute(
                """
                INSERT INTO events (namespace, entity_id, change_type,
                    what_changed, when_ts, why_text, detail_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    event["namespace"],
                    event["entity_id"],
                    event["change_type"],
                    event["what_changed"],
                    event["when_ts"],
                    event["why_text"],
                    json.dumps(detail, sort_keys=True) if detail else None,
                ),
            )

    def restore_revision_snapshot(self, revision: dict[str, Any]) -> None:
        props_json = json.dumps(revision.get("props", {}), sort_keys=True)
        with self._conn() as conn:
            revision_cursor = conn.execute(
                """
                INSERT INTO node_revisions (
                    namespace, node_id, kind, label, props_json,
                    valid_from, valid_to, revision_ts
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    revision["namespace"],
                    revision["node_id"],
                    revision["kind"],
                    revision["label"],
                    props_json,
                    revision.get("valid_from"),
                    revision.get("valid_to"),
                    revision["revision_ts"],
                ),
            )
            _index_revision_conn(
                conn,
                revision_cursor.lastrowid,
                revision["namespace"],
                revision["node_id"],
                revision["label"],
                props_json,
            )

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
            revisions = [_revision_row(r) for r in conn.execute(
                "SELECT * FROM node_revisions WHERE namespace = ?", (namespace,)
            ).fetchall()]
            edge_revisions = [_edge_revision_row(r) for r in conn.execute(
                "SELECT * FROM edge_revisions WHERE namespace = ?", (namespace,)
            ).fetchall()]
            feedback = [dict(r) for r in conn.execute(
                "SELECT namespace, task_key, node_id, session_id, helpful, created_at "
                "FROM context_feedback WHERE namespace = ? ORDER BY task_key, node_id, session_id",
                (namespace,),
            ).fetchall()]
        return {
            "nodes": nodes,
            "edges": edges,
            "events": events,
            "revisions": revisions,
            "edge_revisions": edge_revisions,
            "feedback": feedback,
        }

    def record_context_feedback(
        self,
        *,
        namespace: str,
        task_key: str,
        node_id: str,
        session_id: str,
        helpful: bool,
    ) -> None:
        if not isinstance(helpful, bool):
            raise TypeError("helpful must be a boolean")
        with self._conn() as conn:
            node = conn.execute(
                "SELECT kind FROM nodes WHERE namespace = ? AND id = ?",
                (namespace, node_id),
            ).fetchone()
            if node is None:
                raise ValueError(f"unknown node: {node_id}")
            if node["kind"] != "memory":
                raise ValueError("context feedback can only rate memory nodes")
            conn.execute(
                """INSERT INTO context_feedback (
                       namespace, task_key, node_id, session_id, helpful, created_at
                   ) VALUES (?, ?, ?, ?, ?, ?)
                   ON CONFLICT(namespace, task_key, node_id, session_id)
                   DO UPDATE SET helpful = excluded.helpful, created_at = excluded.created_at""",
                (namespace, task_key, node_id, session_id, int(helpful), _utc_now()),
            )

    def context_feedback_counts(
        self, namespace: str, task_key: str
    ) -> dict[str, dict[str, int]]:
        with self._conn() as conn:
            rows = conn.execute(
                """SELECT node_id, COUNT(*) AS total, SUM(helpful) AS helpful
                   FROM context_feedback WHERE namespace = ? AND task_key = ?
                   GROUP BY node_id""",
                (namespace, task_key),
            ).fetchall()
        return {
            row["node_id"]: {"total": int(row["total"]), "helpful": int(row["helpful"] or 0)}
            for row in rows
        }

    def restore_feedback_snapshot(self, feedback: dict[str, Any]) -> None:
        with self._conn() as conn:
            conn.execute(
                """INSERT OR REPLACE INTO context_feedback (
                       namespace, task_key, node_id, session_id, helpful, created_at
                   ) VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    feedback["namespace"], feedback["task_key"], feedback["node_id"],
                    feedback["session_id"], int(feedback["helpful"]), feedback["created_at"],
                ),
            )


def _fts_query(user: str) -> str:
    tokens = re.findall(r"[A-Za-z0-9_]+", user)
    if not tokens:
        return ""
    return " ".join(f'"{t}"' for t in tokens[:12])


def _index_revision_conn(
    conn: sqlite3.Connection,
    revision_id: int,
    namespace: str,
    node_id: str,
    label: str,
    props_json: str,
) -> None:
    conn.execute(
        """
        INSERT INTO node_revisions_fts (
            rowid, namespace, node_id, revision_id, label, props_text
        ) VALUES (?, ?, ?, ?, ?, ?)
        """,
        (revision_id, namespace, node_id, revision_id, label, props_json),
    )


def _node_row(row: sqlite3.Row) -> dict[str, Any]:
    emb = row["embedding_json"] if "embedding_json" in row.keys() else None
    out: dict[str, Any] = {
        "id": row["id"],
        "namespace": row["namespace"],
        "kind": row["kind"],
        "label": row["label"],
        "props": json.loads(row["props_json"]),
        "valid_from": row["valid_from"],
        "valid_to": row["valid_to"],
        "created_at": row["created_at"],
    }
    if emb:
        out["embedding"] = json.loads(emb)
    return out


def _revision_row(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "revision_id": row["revision_id"],
        "namespace": row["namespace"],
        "node_id": row["node_id"],
        "kind": row["kind"],
        "label": row["label"],
        "props": json.loads(row["props_json"]),
        "valid_from": row["valid_from"],
        "valid_to": row["valid_to"],
        "revision_ts": row["revision_ts"],
    }


def _revision_as_node(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["node_id"],
        "namespace": row["namespace"],
        "as_of_revision_id": row["revision_id"],
        "kind": row["kind"],
        "label": row["label"],
        "props": json.loads(row["props_json"]),
        "valid_from": row["valid_from"],
        "valid_to": row["valid_to"],
        "created_at": row["revision_ts"],
        "as_of_revision_ts": row["revision_ts"],
    }


def _edge_row(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "namespace": row["namespace"],
        "src_id": row["src_id"],
        "dst_id": row["dst_id"],
        "rel_type": row["rel_type"],
        "props": json.loads(row["props_json"]),
        "valid_from": row["valid_from"],
        "valid_to": row["valid_to"],
        "created_at": row["created_at"],
    }


def _edge_revision_row(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "revision_id": row["revision_id"],
        "namespace": row["namespace"],
        "edge_id": row["edge_id"],
        "src_id": row["src_id"],
        "dst_id": row["dst_id"],
        "rel_type": row["rel_type"],
        "props": json.loads(row["props_json"]),
        "valid_from": row["valid_from"],
        "valid_to": row["valid_to"],
        "revision_ts": row["revision_ts"],
    }


def _edge_revision_as_edge(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["edge_id"],
        "namespace": row["namespace"],
        "src_id": row["src_id"],
        "dst_id": row["dst_id"],
        "rel_type": row["rel_type"],
        "props": json.loads(row["props_json"]),
        "valid_from": row["valid_from"],
        "valid_to": row["valid_to"],
        "created_at": row["revision_ts"],
        "as_of_revision_id": row["revision_id"],
        "as_of_revision_ts": row["revision_ts"],
    }


def _event_row(row: sqlite3.Row) -> dict[str, Any]:
    detail = row["detail_json"]
    return {
        "namespace": row["namespace"],
        "entity_id": row["entity_id"],
        "change_type": row["change_type"],
        "what_changed": row["what_changed"],
        "when_ts": row["when_ts"],
        "why_text": row["why_text"],
        "detail": json.loads(detail) if detail else None,
    }
