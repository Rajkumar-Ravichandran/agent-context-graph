"""stdio MCP server (optional dependency: mcp)."""

from __future__ import annotations

import json

from .context import build_context, canonical_context_json
from .feedback import task_fingerprint, validate_session_id
from .ingest import ingest_batch
from .models import SCHEMA_VERSION
from .need_graph import check_need_graph_evidence
from .query import traverse
from .store import GraphStore
from .temporal import as_of_payload, history_payload, temporal_summary_payload


def run_stdio(store: GraphStore, *, namespace: str) -> None:
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError as exc:
        raise RuntimeError(
            "MCP support requires: pip install 'agent-context-graph[mcp]'"
        ) from exc

    mcp = FastMCP("agent-context-graph")

    @mcp.tool()
    def contextgraph_search(query: str, kind: str | None = None) -> str:
        """Keyword FTS search over nodes in the configured namespace."""
        hits = store.search_fts(namespace, query, kind=kind)
        return json.dumps({"schema_version": SCHEMA_VERSION, "hits": hits}, sort_keys=True)

    @mcp.tool()
    def contextgraph_traverse(
        node_id: str,
        max_depth: int = 2,
        rel_types: list[str] | None = None,
        at_ts: str | None = None,
    ) -> str:
        """BFS traverse from node_id, optionally using historical node and edge states."""
        payload = traverse(
            store,
            namespace=namespace,
            start_id=node_id,
            max_depth=max_depth,
            rel_types=rel_types,
            at_ts=at_ts,
        )
        return json.dumps(payload, sort_keys=True)

    @mcp.tool()
    def contextgraph_context(
        task: str,
        start_node_id: str | None = None,
        max_depth: int = 2,
        hybrid_embedding: bool = False,
        memory_scope: dict[str, str] | None = None,
        max_context_bytes: int | None = None,
        at_ts: str | None = None,
        deduplicate_exact: bool = False,
        use_feedback: bool = False,
        include_omitted_node_ids: bool = False,
    ) -> str:
        """Hybrid context with optional scope, time, and canonical JSON byte cap."""
        payload = build_context(
            store,
            namespace=namespace,
            task=task,
            start_id=start_node_id,
            max_depth=max_depth,
            use_embedding=hybrid_embedding,
            memory_scope=memory_scope,
            max_context_bytes=max_context_bytes,
            at_ts=at_ts,
            deduplicate_exact=deduplicate_exact,
            use_feedback=use_feedback,
            include_omitted_node_ids=include_omitted_node_ids,
        )
        if max_context_bytes is None:
            return json.dumps(payload, sort_keys=True)
        return canonical_context_json(payload)

    @mcp.tool()
    def contextgraph_feedback(
        task: str, node_id: str, session_id: str, rating: str
    ) -> str:
        """Record or replace one task-specific helpful or unhelpful context rating."""
        if not isinstance(rating, str) or rating not in {"helpful", "unhelpful"}:
            raise ValueError("rating must be helpful or unhelpful")
        store.record_context_feedback(
            namespace=namespace,
            task_key=task_fingerprint(task),
            node_id=node_id,
            session_id=validate_session_id(session_id),
            helpful=rating == "helpful",
        )
        return json.dumps({"status": "ok", "node_id": node_id}, sort_keys=True)

    @mcp.tool()
    def contextgraph_get_node(node_id: str) -> str:
        """Fetch one node and incident edges."""
        node = store.get_node(namespace, node_id)
        if node is None:
            return json.dumps({"schema_version": SCHEMA_VERSION, "error": "not_found"})
        return json.dumps({
            "schema_version": SCHEMA_VERSION,
            "node": node,
            "edges": store.incident_edges(namespace, node_id),
        }, sort_keys=True)

    @mcp.tool()
    def contextgraph_temporal_summary(entity_id: str) -> str:
        """Recent what/when/why lines for an entity."""
        payload = temporal_summary_payload(store, namespace, entity_id)
        return json.dumps(payload, sort_keys=True)

    @mcp.tool()
    def contextgraph_history(entity_id: str) -> str:
        """Full revision and event history for an entity (same JSON as acg history / HTTP /v1/history)."""
        payload = history_payload(store, namespace, entity_id)
        return json.dumps(payload, sort_keys=True)

    @mcp.tool()
    def contextgraph_as_of(entity_id: str, at_ts: str) -> str:
        """Node snapshot valid at ISO timestamp."""
        payload = as_of_payload(store, namespace, entity_id, at_ts)
        return json.dumps(payload, sort_keys=True)

    @mcp.tool()
    def contextgraph_recall_check() -> str:
        """Verify pinned published_metrics recalls meet baselines floors (parity with CLI/HTTP)."""
        from .recall_report import check_published_recall_payload

        return json.dumps(check_published_recall_payload(), sort_keys=True)

    @mcp.tool()
    def contextgraph_need_graph_check(
        start_id: str,
        required_evidence: list[str],
        max_depth: int = 3,
    ) -> str:
        """Verify required evidence node ids are reachable from start_id (parity with CLI/HTTP)."""
        payload = check_need_graph_evidence(
            store,
            namespace=namespace,
            start_id=start_id,
            required_evidence=required_evidence,
            max_depth=max_depth,
        )
        return json.dumps(payload, sort_keys=True)

    @mcp.tool()
    def contextgraph_ingest_batch(records_json: str) -> str:
        """Ingest a JSON array of node/edge records (record_type field)."""
        items = json.loads(records_json)
        if not isinstance(items, list):
            raise ValueError("records_json must be a JSON array")
        counts = ingest_batch(store, items, namespace=namespace)
        return json.dumps({"schema_version": SCHEMA_VERSION, **counts}, sort_keys=True)

    mcp.run(transport="stdio")
