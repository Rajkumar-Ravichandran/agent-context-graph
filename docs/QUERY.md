# Query model

## Search (`acg search`)

Uses SQLite **FTS5** (`nodes_fts`) over `label` and serialized props. Each hit includes:

- `fts_score` — derived from `bm25` (higher is better in API)
- `snippet` — label (v0.2)

Falls back to `LIKE` only when FTS returns no rows.

## Traverse (`acg traverse`)

Deterministic BFS with optional `rel_type` allowlist and `max_depth` cap. Returns `nodes`, `edges`, and `paths`. Pass `--at-ts` to traverse node and edge revisions at a timezone-aware timestamp. HTTP accepts `at_ts` on `/v1/traverse`; MCP accepts it on `contextgraph_traverse`.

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

### Collapse exact duplicate memories

Pass `--deduplicate-exact` to remove exact duplicate, isolated memory nodes from the returned
context. The filter compares each node's label, properties, and validity window. It keeps one
highest-ranked copy, reports removed IDs in `deduplicated_node_ids`, and keeps every memory node
that has an incident edge. Different properties or validity windows remain separate. This is an
opt-in output filter; it does not change stored graph data or the default ranking. HTTP accepts
`deduplicate_exact=true` on `/v1/context`. MCP accepts `deduplicate_exact=true` on
`contextgraph_context`.

```bash
acg context --db ./acg-demo.db --namespace demo \
  --task "payments retry timeout" --deduplicate-exact
```

### Task-specific context feedback

Record a helpful or unhelpful rating for a memory node and task. Use a stable session identifier
so a repeated rating from the same session replaces the prior rating:

```bash
acg feedback --db context.db --namespace work --task "deploy service safely" \
  --node-id memory:deploy-checklist --session-id run-42 --rating helpful
acg context --db context.db --namespace work --task "deploy service safely" --use-feedback
```

Feedback ranking is opt-in. It applies only to memory nodes and the matching normalized task.
It uses a smoothed helpful-rate multiplier, with a neutral value when there is no feedback.
Raw task text is not stored in the feedback table. The stored SHA-256 task fingerprint is not
anonymization and may be guessable for short or predictable tasks. Feedback is namespace-scoped,
included in portable bundles, and unavailable for historical `--at-ts` queries.

### Reflect on a memory claim

`acg reflect` summarizes explicit evidence edges for a `memory` or `knowledge` node. Add
`SUPPORTED_BY` or `CONTRADICTED_BY` edges from the claim node to evidence nodes. The report counts
distinct evidence nodes per relation, so duplicate edges do not inflate the counts. If an evidence
node has both relations, the report is `contested`. Incoming edges do not count.

```bash
acg reflect --db ./acg-demo.db --namespace demo --id memory:retry-policy
acg reflect --db ./acg-demo.db --namespace demo --id memory:retry-policy \
  --at-ts 2026-01-15T00:00:00Z
```

Statuses report recorded graph relationships only: `unsubstantiated`, `support_recorded`,
`contradiction_recorded`, or `contested`. They do not judge evidence quality, assign confidence,
resolve conflicts, or establish truth. `--at-ts` uses the graph's revision history and validity
windows. This is a local, deterministic reflection report. It does not call a model. Hindsight's
popular memory system also separates retain, recall, and reflect; ACG uses that workflow idea for
auditable graph evidence, with different behavior and limits: [Hindsight](https://github.com/hindsightai/hindsight).

### Scope reusable memory

Memory nodes can carry an exact scope in `props.scope`. Pass the same JSON object to `acg context`
to keep only memory nodes with that scope. The filter applies to memory seeds and memory nodes
reached by graph traversal. Other node kinds remain available as normal. Memory nodes without a
scope are excluded when a scope filter is active. Without the flag, retrieval behavior is
unchanged.

```bash
acg context --db ./acg-demo.db --namespace demo \
  --task "payments retry timeout" \
  --memory-scope '{"domain":"payments","stage":"prod"}'
```

Scope matching requires exact object equality. This prevents a lesson for one domain or stage
from entering a task context with a different declared scope. It does not prove that the lesson
is correct, current, or safe. HTTP accepts the same object as a URL-encoded `memory_scope` JSON
query value. The MCP `contextgraph_context` tool accepts it as an optional object argument.

### Bound context size

Pass a positive `max_context_bytes` value to keep the response within a byte limit:

```bash
acg context --db ./acg-demo.db --namespace demo \
  --task "payments retry timeout" --max-context-bytes 12000 \
  --include-omitted-node-ids
```

The byte count is the UTF-8 size of canonical compact JSON with sorted keys. The CLI, HTTP, and
MCP interfaces use this same compact form when the option is set, so the serialized JSON body
does not exceed the cap. The CLI newline is a line terminator and is not part of the JSON body.
The count includes the `context_budget` report. `nodes_omitted` counts nodes removed by the normal
result limit or the byte cap. `edges_omitted` counts edges from the unbudgeted response that do
not remain after node selection. `node_embedding_payloads_removed` counts embedding fields
removed from retained nodes.
Budgeted output keeps whole nodes and edges only. It removes node embedding payloads after ranking,
so score values do not change. It does not estimate model tokens. A limit too small for the response
metadata returns an error. Without the option, the response is unchanged. HTTP uses the
`max_context_bytes` query parameter. MCP accepts `max_context_bytes` as an optional integer
argument.

For an opt-in recoverable budget, add `--include-omitted-node-ids` to the CLI command or set
`include_omitted_node_ids=true` on HTTP and MCP context requests. The report then lists IDs for
nodes that did not fit. For current context, fetch a full node with `GET /v1/node?id=...` or
`contextgraph_get_node`. For a request with `at_ts`, fetch the matching historical node with
`GET /v1/as-of?id=...&at_ts=...` or `contextgraph_as_of`; the current node endpoint does not
return the historical version. The ID list is part of the byte cap. If the list and required
metadata do not fit, the request fails with an error. This preserves node content for on-demand
retrieval; it does not compress or summarize node content.

### Point-in-time context

Pass a timezone-aware ISO timestamp with `acg context --at-ts` to search historical node revisions,
filter nodes and relationships by their validity windows, and return the matching graph state at
that time. HTTP accepts `at_ts` on `/v1/context`; MCP accepts `at_ts` on `contextgraph_context`.
Changed edges keep their previous endpoints, relationship type, properties, and validity window in
`edge_revisions`. Edges that are unchanged by ingest do not create a revision.
Historical search uses deterministic FTS5 term matching
because node revisions do not store embeddings. It rejects `--hybrid-embedding` with `--at-ts`
instead of ranking old node text with current vectors. Current and historical candidates use the
same BM25-based score. Historical search returns an error when more than 1,000 candidate versions
match. This limits application result processing; FTS5 can still evaluate a large set of matching
postings. Use a more specific task. Without a timestamp, context behavior is unchanged.

## Hybrid embedding (optional)

```bash
acg context --hybrid-embedding --w-embedding 0.15 ...
```

Uses deterministic **`acg-hash-v1`** vectors stored on current nodes (`embedding_json` in DB schema v5). Scores add an `embedding` term; weights are returned in the payload. Not a hosted model — swap vectors later while keeping the same fusion shape.

HTTP (`acg serve`): `GET /v1/context?...&hybrid_embedding=true` — same fusion fields as the CLI flag.

MCP (`contextgraph_context`): pass `hybrid_embedding=true` on the tool — same `build_context` payload shape as CLI/HTTP.

## Temporal reads (`acg history`, `acg as-of`)

Revision-backed views: `acg history` lists `events` + `node_revisions` for an entity; `acg as-of --ts` returns the node label/props valid at that timestamp (not the live row if it was updated later).

HTTP (`acg serve`):

- `GET /v1/history?namespace=…&id=…` — same JSON as CLI `acg history`.
- `GET /v1/as-of?namespace=…&id=…&at_ts=…` — same JSON as CLI `acg as-of` (`ts` accepted as alias for `at_ts`).
- `GET /v1/temporal-summary?namespace=…&id=…` — same JSON as MCP `contextgraph_temporal_summary`.

MCP: `contextgraph_history` and `contextgraph_as_of` return the same JSON payloads; `contextgraph_temporal_summary` matches HTTP `/v1/temporal-summary`.

## Need-graph evidence (`acg need-graph check`)

TraceBench/discover **need_graph** tasks require specific evidence node ids to be reachable from a policy `start_id` within `max_depth`:

```bash
acg need-graph check --db ./acg.db --namespace audexp \
  --start-id decision:audit-export-policy \
  --evidence doc:audit-export-runbook --evidence trace:audit-export-2026-06
```

Exits **0** when `evidence_ok` is true; prints JSON with `missing_evidence` otherwise.

HTTP: `GET /v1/need-graph/check?namespace=…&start_id=…&evidence=…&evidence=…&max_depth=3`

MCP: `contextgraph_need_graph_check`

## Published recall (`acg recall-report`)

Roll up pinned **`published_metrics*.json`** (default, scale, props tiers) with per-fixture floors from **`baselines*.json`**:

```bash
acg recall-report --format json
acg recall-report --format markdown   # writes data/benchmarks/RECALL_REPORT.md
acg recall-report --check             # exit 1 if below baselines*.json floors
```

`--check` prints JSON with `recall_ok` (same rollup as `--format json`).

HTTP: `GET /v1/recall/check` (no namespace; same JSON as `--check`).

MCP: `contextgraph_recall_check`.

Local check: [`eval/check_published_recall_report.py`](../eval/check_published_recall_report.py).
