# Primitives

| Kind | Use |
|------|-----|
| `decision` | Ship/hold choices with validity window |
| `trace` | Agent run segments, tool calls |
| `doc` | Documents or specs |
| `relationship` | Explicit link entities |
| `memory` | Agent-learned preferences |
| `knowledge` | Team ownership, policies |
| `entity` | Code, services, functions |

Temporal ledger: every upsert appends an `events` row (`what_changed`, `when_ts`, `why_text`).

JSONL ingest: set `record_type` to `node` or `edge`. All rows share one `namespace` (or per-line namespaces when `multi_namespace` ingest is enabled for benchmark fixtures).

## Review-grade checks

- **Validate before ingest:** `acg validate --strict-edges` against `schemas/node_kinds.json` and `edge_rules.json`; local checks run [`eval/check_manifest_fixtures_validate.py`](../eval/check_manifest_fixtures_validate.py) on every manifest fixture (`tests/test_manifest_fixtures_validate.py`).
- **Namespace isolation:** FTS and traverse never return nodes outside the requested namespace (see `tests/test_namespace_isolation.py`); HTTP `GET /v1/search`, `/v1/traverse`, `/v1/node` mirror store helpers (`tests/test_http_search_traverse.py`, `tests/test_http_node.py`).
- **Temporal graph traversal:** `traverse --at-ts`, HTTP `/v1/traverse?at_ts=…`, MCP `contextgraph_traverse(at_ts=…)`, and timestamped context use historical node and edge states. Edge updates preserve prior endpoints, relationship types, properties, and validity windows (`tests/test_temporal_edges.py`, `tests/test_http_context_fusion.py`, `tests/test_temporal_context.py`).
- **Temporal HTTP/MCP parity:** `GET /v1/history`, `GET /v1/as-of`, `GET /v1/temporal-summary`, and MCP `contextgraph_history` / `contextgraph_as_of` / `contextgraph_temporal_summary` share `temporal.py` payloads (`tests/test_http_temporal.py`, `tests/test_mcp_temporal.py`, `tests/test_temporal.py`); bench policy ladders on HTTP/MCP — history, as-of, summary (`tests/bench_policy_cases.py` drives `test_http_bench_policy_*.py` / `test_mcp_bench_policy_*.py`).
- **Portable bundle DR:** `export-bundle` / `import-bundle` round-trip nodes, edges, events, node revisions, and **edge revisions** without synthesizing new ledger rows (`tests/test_bundle_roundtrip.py`).
- **Explicit fusion:** `acg context`, HTTP `GET /v1/context`, and MCP `contextgraph_context` (incl. `hybrid_embedding`) share `build_context` fusion (`tests/test_context_fusion_contract.py`, `tests/test_cli_context_fusion.py`, `tests/test_http_context_fusion.py`, `tests/test_mcp_context_fusion.py`, `tests/test_query_md_parity.py`); BYO **`props-supplied-v1`** on bench JSONL (`tests/test_http_props_supplied_hybrid.py`, `tests/test_mcp_props_supplied_hybrid.py`); default-tier hybrid on bench ladders (`tests/bench_hybrid_cases.py` synced with `bench_policy_cases.py`, `tests/test_http_bench_hybrid_context.py`, `tests/test_mcp_bench_hybrid_context.py`, `tests/test_bench_surface_cases_sync.py`).
- **MCP query parity:** `contextgraph_search`, `contextgraph_traverse`, and `contextgraph_get_node` mirror store/HTTP semantics (`tests/test_mcp_query_parity.py`, `tests/test_http_search_traverse.py`, `tests/test_http_node.py`).
- **MCP ingest parity:** `contextgraph_ingest_batch` uses `ingest_batch` with `schema_version` counts (`tests/test_mcp_ingest_batch.py`).
- **MCP doc parity:** every tool in [MCP.md](MCP.md) has a pytest reference (`tests/test_mcp_md_parity.py`).
- **Temporal reads:** `as-of` returns the version active at the requested update time. Historical snapshots apply through their update timestamp. The current node applies after the latest update timestamp. A query before ingest returns no node unless an explicit `valid_from` marks the node as effective earlier (`tests/test_temporal.py`).
- **Policy bench temporal:** every discover profile with `need_graph.start_id` on a `decision:` node requires `valid_from` in JSONL; ingest + as-of before/at gate ([`eval/check_manifest_policy_temporal.py`](../eval/check_manifest_policy_temporal.py), `tests/test_bench_ladder_temporal.py`).
- **Need-graph evidence:** `acg need-graph check`, `GET /v1/need-graph/check`, MCP `contextgraph_need_graph_check` — same reachability rule as discover `need_graph_evidence` tasks (`check_need_graph_evidence` in `need_graph.py`; `tests/test_need_graph_check.py`, `tests/test_http_need_graph_check.py`).
- **Published recall gate:** `acg recall-report --check`, `GET /v1/recall/check`, MCP `contextgraph_recall_check` — shared `check_published_recall_payload` (`tests/test_cli_recall_report.py`, `tests/test_http_recall_check.py`; local check via `check_published_recall_report.py`).
- **Eval artifacts:** `acg bench`, `export-discover`, and TraceBench `acg-discover-import` share the same gold-path semantics documented in [BENCH.md](BENCH.md) and [TRACE_BENCH.md](TRACE_BENCH.md). Human-readable pinned recalls: `acg recall-report` / [`data/benchmarks/RECALL_REPORT.md`](../data/benchmarks/RECALL_REPORT.md) (logic in `acg.recall_report`). Portfolio export may remap bench `namespace` per profile via `portfolio_namespace` when multiple fixtures share node ids (scale tier; `tests/test_discover_portfolio_namespace.py`).
- **Scale synthetic benches:** manifest scale tier bijects with `synthetic_bench.PRESETS` (`hub-60`…`hub-420`); default `synthetic-hub-40` ↔ `hub-40`; JSONL via `generate_synthetic_bench.py` — [`eval/check_synthetic_scale_presets.py`](../eval/check_synthetic_scale_presets.py).
- **Local eval gates:** `published_metrics.json` parity via `check_bench_report.py` (FTS + hybrid); `eval/check_baselines_tiers.py` + `baselines*.json` FTS floors per tier (`tests/test_bench_baselines.py`, `tests/test_bench_baselines_scale.py`, `tests/test_bench_baselines_props.py`); hybrid embedding recall uses the same floors (`tests/test_bench_baselines_hybrid.py`); props-tier metrics, portfolio golden, `check_discover_portfolio_profiles.py` (need-graph refs + golden parity), and forbidden naming policy run through local checks in [`CI.md`](CI.md).
