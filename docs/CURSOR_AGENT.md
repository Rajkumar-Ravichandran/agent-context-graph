# Cursor agent integration (sketch)

1. **Namespace per repo or feature** — e.g. `namespace: my-service-main`.
2. After meaningful tool runs, append JSONL or call MCP `contextgraph_ingest_batch` with:
   - `kind: trace` for tool-name + outcome
   - `kind: decision` when the agent commits to an approach (`props.status`)
3. Before large edits, call `contextgraph_context` with the task string and optional `start_node_id` from your architecture doc node.
4. Gate merges with `acg validate` on committed `graph/*.jsonl` files.

This keeps agent memory **git-diffable** and compatible with TraceBench need-graph exports.