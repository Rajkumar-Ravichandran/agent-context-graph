# Architecture (v0.1)

```mermaid
flowchart LR
  subgraph ingest
    JSONL[JSONL / MCP ingest]
  end
  subgraph store
    SQL[(SQLite acg.db)]
    N[nodes]
    E[edges]
    EV[events]
    NR[node_revisions]
    ER[edge_revisions]
    SQL --> N
    SQL --> E
    SQL --> EV
    SQL --> NR
    SQL --> ER
  end
  subgraph access
    CLI[acg CLI]
    MCP[MCP stdio]
    EXP[bundle export]
  end
  JSONL --> SQL
  CLI --> SQL
  MCP --> SQL
  SQL --> EXP
```

## Tables

- **nodes** — `id`, `namespace`, `kind`, `label`, `props_json`, `valid_from`, `valid_to`, `created_at`
- **edges** — `id`, `namespace`, `src_id`, `dst_id`, `rel_type`, `props_json`, `valid_from`, `valid_to`, `created_at`
- **node_revisions** — prior node states with validity windows and revision timestamps
- **edge_revisions** — prior relationship endpoints, type, properties, validity windows, and revision timestamps
- **events** — temporal ledger: `entity_id`, `change_type`, `what_changed`, `when_ts`, `why`

## Isolation

`namespace` is enforced on every query. One file can host many agent tenants (e.g. per-customer graphs in v0.3).

## Traverse

BFS from a start node, optional `rel_type` allowlist, `max_depth` cap (default 4), and optional timezone-aware `at_ts`. Historical traversal uses revision-backed node and edge states. Returns nodes, edges, and paths for agent consumption.

## Export bundle

`manifest.json` + node/edge, event, and revision JSONL files for cold storage (S3-compatible layout: `s3://bucket/acg/{namespace}/{version}/...`).
