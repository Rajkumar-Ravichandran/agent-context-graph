# MCP tools

Run:

```bash
acg mcp --db ./acg.db --namespace demo
```

| Tool | Purpose |
|------|---------|
| `contextgraph_search` | FTS search (`schema_version` + `hits`; parity with `/v1/search`) |
| `contextgraph_traverse` | BFS from a node; optional historical `at_ts` (same payload as `/v1/traverse`) |
| `contextgraph_context` | Hybrid task context; optional `memory_scope`, `at_ts`, `deduplicate_exact`, `use_feedback`, and recoverable budget node IDs; set `hybrid_embedding=true` for current-state `acg-hash-v1` fusion |
| `contextgraph_feedback` | Record or replace a task-specific helpful or unhelpful memory rating by `session_id` |
| `contextgraph_get_node` | Node + incident edges |
| `contextgraph_temporal_summary` | Recent what/when/why text |
| `contextgraph_history` | Full events + revisions JSON (parity with CLI/HTTP) |
| `contextgraph_as_of` | Node at ISO timestamp |
| `contextgraph_need_graph_check` | Reachability check for `required_evidence` from `start_id` |
| `contextgraph_recall_check` | Pinned `published_metrics` recalls vs `baselines*.json` floors |
| `contextgraph_ingest_batch` | JSON array of `record_type` rows |

Requires `pip install 'agent-context-graph[mcp]'`.

`memory_scope` is an optional object such as `{"domain":"payments","stage":"prod"}`.
When set, the tool includes memory nodes only when `props.scope` is exactly equal. Other node
kinds remain available. `max_context_bytes` is an optional positive integer that sets a byte cap
for the returned canonical compact JSON and omits node embedding payloads after ranking. See
[QUERY.md](QUERY.md#scope-reusable-memory) and [QUERY.md](QUERY.md#bound-context-size) for limits.
Set `include_omitted_node_ids=true` with a byte cap to list IDs for nodes that did not fit. Fetch
current content with `contextgraph_get_node`. When the context request uses `at_ts`, fetch the
matching historical version with `contextgraph_as_of`. The ID list counts toward the cap.
`at_ts` accepts a timezone-aware ISO timestamp and searches node revisions and edge revisions at that time.
Historical search does not support embeddings. It stops when more than 1,000 node IDs match; use a
more specific task. See
[QUERY.md](QUERY.md#point-in-time-context).
`deduplicate_exact=true` removes exact duplicate isolated memory nodes from the returned context.
It keeps graph-linked nodes and returns the removed IDs. The default is false. See
[QUERY.md](QUERY.md#collapse-exact-duplicate-memories).
