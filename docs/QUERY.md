# Query model

## Search (`acg search`)

Uses SQLite **FTS5** (`nodes_fts`) over `label` and serialized props. Each hit includes:

- `fts_score` — derived from `bm25` (higher is better in API)
- `snippet` — label (v0.2)

Falls back to `LIKE` only when FTS returns no rows.

## Traverse (`acg traverse`)

Deterministic BFS with optional `rel_type` allowlist and `max_depth` cap. Returns `nodes`, `edges`, and `paths`.

## Context (`acg context`)

Single agent entrypoint:

1. FTS seeds from `--task`
2. Optional `--from` seed (score boosted to 1.0)
3. Traverse from each seed
4. Merge with explicit scores:

```
combined = w_fts * fts_score + w_graph * graph_proximity
```

Defaults: `w_fts=0.55`, `w_graph=0.45` (see `src/acg/context.py`).

Response `nodes[]` items include `scores: { fts, graph_proximity, combined }`.

## Hybrid embedding (optional)

```bash
acg context --hybrid-embedding --w-embedding 0.15 ...
```

Uses deterministic **`acg-hash-v1`** vectors stored on each node (`embedding_json` in DB schema v3). Scores add an `embedding` term; weights are returned in the payload. Not a hosted model — swap vectors later while keeping the same fusion shape.

HTTP (`acg serve`): `GET /v1/context?...&hybrid_embedding=true` — same fusion fields as the CLI flag.

MCP (`contextgraph_context`): pass `hybrid_embedding=true` on the tool — same `build_context` payload shape as CLI/HTTP.