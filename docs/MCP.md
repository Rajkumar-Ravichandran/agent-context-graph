# MCP tools

Run:

```bash
acg mcp --db ./acg.db --namespace demo
```

| Tool | Purpose |
|------|---------|
| `contextgraph_search` | FTS search (`schema_version` + `hits`; parity with `/v1/search`) |
| `contextgraph_traverse` | BFS from a node (same payload as `/v1/traverse`) |
| `contextgraph_context` | Hybrid task context; set `hybrid_embedding=true` for `acg-hash-v1` fusion |
| `contextgraph_get_node` | Node + incident edges |
| `contextgraph_temporal_summary` | Recent what/when/why text |
| `contextgraph_history` | Full events + revisions JSON (parity with CLI/HTTP) |
| `contextgraph_as_of` | Node at ISO timestamp |
| `contextgraph_need_graph_check` | Reachability check for `required_evidence` from `start_id` |
| `contextgraph_recall_check` | Pinned `published_metrics` recalls vs `baselines*.json` floors |
| `contextgraph_ingest_batch` | JSON array of `record_type` rows |

Requires `pip install 'agent-context-graph[mcp]'`.