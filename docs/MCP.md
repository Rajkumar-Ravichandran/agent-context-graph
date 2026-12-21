# MCP tools

Run:

```bash
acg mcp --db ./acg-demo.db --namespace demo
```

Configure in Cursor / Claude Desktop as a stdio MCP server.

| Tool | Purpose |
|------|---------|
| `contextgraph_search` | Keyword search nodes in namespace (`query`, optional `kind`) |
| `contextgraph_traverse` | BFS from `node_id`, `max_depth`, optional `rel_types[]` |
| `contextgraph_get_node` | Fetch one node + incident edges |
| `contextgraph_ingest_batch` | Insert nodes/edges from JSON array (validated) |

All tools return JSON text with `schema_version: 1`.