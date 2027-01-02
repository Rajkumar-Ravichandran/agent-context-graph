"""Read-only JSON HTTP API (stdlib)."""

from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse

from .context import build_context, canonical_context_json
from .query import traverse
from .store import GraphStore
from .temporal import as_of_payload, history_payload, temporal_summary_payload


def _query_flag(values: list[str] | None) -> bool:
    raw = (values or [""])[0].strip().lower()
    return raw in ("1", "true", "yes", "on")


def run_http(
    store: GraphStore,
    *,
    host: str = "127.0.0.1",
    port: int = 8791,
    default_namespace: str | None = None,
    read_token: str | None = None,
) -> None:
    ns_default = default_namespace
    token = read_token or os.environ.get("ACG_READ_TOKEN") or None
    if token is not None and not token.strip():
        token = None

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:
            return

        def _json(
            self, status: int, payload: dict[str, Any], *, compact: bool = False
        ) -> None:
            encoded = (
                canonical_context_json(payload)
                if compact
                else json.dumps(payload, sort_keys=True)
            )
            body = encoded.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _authorized(self, path: str) -> bool:
            if not token or path == "/health":
                return True
            header = self.headers.get("Authorization", "")
            if not header.startswith("Bearer "):
                return False
            return header[7:].strip() == token

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            if not self._authorized(parsed.path):
                self._json(401, {"error": "unauthorized"})
                return
            qs = parse_qs(parsed.query)
            if parsed.path == "/health":
                self._json(200, {"status": "ok", "auth_required": bool(token)})
                return
            if parsed.path == "/v1/recall/check":
                from .recall_report import check_published_recall_payload

                self._json(200, check_published_recall_payload())
                return
            ns = (qs.get("namespace") or [None])[0] or ns_default
            if not ns:
                self._json(400, {"error": "namespace query param required"})
                return
            try:
                if parsed.path == "/v1/search":
                    query = (qs.get("q") or [""])[0]
                    kind = (qs.get("kind") or [None])[0]
                    hits = store.search_fts(ns, query, kind=kind)
                    self._json(200, {"hits": hits})
                    return
                if parsed.path == "/v1/traverse":
                    start = (qs.get("from") or [None])[0]
                    depth = int((qs.get("depth") or ["2"])[0])
                    at_ts = (qs.get("at_ts") or [None])[0]
                    if not start:
                        self._json(400, {"error": "from required"})
                        return
                    payload = traverse(
                        store, namespace=ns, start_id=start, max_depth=depth,
                        at_ts=at_ts,
                    )
                    self._json(200, payload)
                    return
                if parsed.path == "/v1/context":
                    task = (qs.get("task") or [""])[0]
                    start = (qs.get("from") or [None])[0]
                    depth = int((qs.get("depth") or ["2"])[0])
                    hybrid = _query_flag(qs.get("hybrid_embedding"))
                    deduplicate_exact = _query_flag(qs.get("deduplicate_exact"))
                    use_feedback = _query_flag(qs.get("use_feedback"))
                    include_omitted_node_ids = _query_flag(
                        qs.get("include_omitted_node_ids")
                    )
                    scope_raw = (qs.get("memory_scope") or [None])[0]
                    try:
                        memory_scope = (
                            json.loads(scope_raw) if scope_raw is not None else None
                        )
                    except json.JSONDecodeError as exc:
                        raise ValueError("memory_scope must be a JSON object") from exc
                    max_context_bytes_raw = (qs.get("max_context_bytes") or [None])[0]
                    max_context_bytes = (
                        int(max_context_bytes_raw)
                        if max_context_bytes_raw is not None
                        else None
                    )
                    at_ts = (qs.get("at_ts") or [None])[0]
                    payload = build_context(
                        store,
                        namespace=ns,
                        task=task,
                        start_id=start,
                        max_depth=depth,
                        use_embedding=hybrid,
                        memory_scope=memory_scope,
                        max_context_bytes=max_context_bytes,
                        include_omitted_node_ids=include_omitted_node_ids,
                        at_ts=at_ts,
                        deduplicate_exact=deduplicate_exact,
                        use_feedback=use_feedback,
                    )
                    self._json(200, payload, compact=max_context_bytes is not None)
                    return
                if parsed.path == "/v1/node":
                    node_id = (qs.get("id") or [None])[0]
                    if not node_id:
                        self._json(400, {"error": "id required"})
                        return
                    node = store.get_node(ns, node_id)
                    self._json(200, {"node": node})
                    return
                if parsed.path == "/v1/history":
                    entity_id = (qs.get("id") or [None])[0]
                    if not entity_id:
                        self._json(400, {"error": "id required"})
                        return
                    payload = history_payload(store, ns, entity_id)
                    self._json(200, payload)
                    return
                if parsed.path == "/v1/as-of":
                    entity_id = (qs.get("id") or [None])[0]
                    at_ts = (qs.get("at_ts") or qs.get("ts") or [None])[0]
                    if not entity_id:
                        self._json(400, {"error": "id required"})
                        return
                    if not at_ts:
                        self._json(400, {"error": "at_ts required"})
                        return
                    payload = as_of_payload(store, ns, entity_id, at_ts)
                    self._json(200, payload)
                    return
                if parsed.path == "/v1/temporal-summary":
                    entity_id = (qs.get("id") or [None])[0]
                    if not entity_id:
                        self._json(400, {"error": "id required"})
                        return
                    payload = temporal_summary_payload(store, ns, entity_id)
                    self._json(200, payload)
                    return
                if parsed.path == "/v1/need-graph/check":
                    from .need_graph import check_need_graph_evidence

                    start_id = (qs.get("start_id") or qs.get("from") or [None])[0]
                    evidence = qs.get("evidence") or []
                    depth = int((qs.get("max_depth") or qs.get("depth") or ["3"])[0])
                    if not start_id:
                        self._json(400, {"error": "start_id required"})
                        return
                    if not evidence:
                        self._json(400, {"error": "evidence required (repeat query param)"})
                        return
                    payload = check_need_graph_evidence(
                        store,
                        namespace=ns,
                        start_id=start_id,
                        required_evidence=evidence,
                        max_depth=depth,
                    )
                    self._json(200, payload)
                    return
                self._json(404, {"error": "not found"})
            except ValueError as exc:
                self._json(400, {"error": str(exc)})

    server = ThreadingHTTPServer((host, port), Handler)
    server.serve_forever()
