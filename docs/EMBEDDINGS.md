# Embeddings (explicit fusion)

Hybrid `acg context --hybrid-embedding` adds an `embedding` score term. Every stored vector records **`model`** (provider id) in `embedding_json`.

## Built-in providers

```bash
acg providers --json
```

| Provider | Use |
|----------|-----|
| `acg-hash-v1` | Default deterministic local vectors (no network). |
| `props-supplied-v1` | Pipelines write `props._acg_embedding.vector` + optional `model`; hash fallback if missing. |

Select at runtime:

```bash
export ACG_EMBEDDING_PROVIDER=acg-hash-v1   # default
```

## External model pipelines (BYO vectors)

ACG does not call third-party APIs in core. Compute embeddings offline, then ingest:

```json
{"record_type": "node", "id": "entity:x", "kind": "entity", "label": "X", "namespace": "demo",
 "props": {"_acg_embedding": {"vector": [0.01, 0.02, ...], "model": "your-model-v1"}}}
```

Set `ACG_EMBEDDING_PROVIDER=props-supplied-v1` before ingest/context. Fusion weights remain visible in API output (`weights.embedding`, per-node `scores.embedding`).

Optional bench tier (`tier: props_embedding` in manifest): fixture `auth-middleware-props-supplied` (discover profile uses `portfolio_namespace: demo-props-supplied`; `props-supplied-v1` via manifest `embedding_provider` during export embedding recall tasks) with `props._acg_embedding` vectors — run `acg bench --include-props-embedding`; local checks compare results with [`published_metrics_props.json`](../data/benchmarks/published_metrics_props.json). Regenerate JSONL: `python scripts/emit_props_supplied_sketch_fixture.py`; refresh metrics: `python eval/refresh_published_metrics.py --include-props-embedding`.

## Bench & published metrics

For a faster local FTS-only pass (no hybrid rows, not full-smoke-complete):

```bash
acg bench --fts-only
python eval/check_bench_report.py /tmp/bench.json --fts-only
```

Default `acg bench` runs every manifest fixture twice: FTS/graph only (`all_fixtures`) and hybrid embedding (`all_fixtures_hybrid_embedding`, provider `acg-hash-v1`). Local checks compare both blocks to [`published_metrics.json`](../data/benchmarks/published_metrics.json) via [`eval/check_bench_report.py`](../eval/check_bench_report.py) (`fixtures` + `fixtures_hybrid_embedding`). Use `--include-scale` to compare scale rows with `published_metrics_scale.json`.

Refresh pinned recalls after intentional bench changes:

```bash
python eval/refresh_published_metrics.py
python eval/refresh_published_metrics.py --include-scale
python eval/refresh_published_metrics.py --include-props-embedding
```

Human-readable rollup across default, scale, and props tiers: [`RECALL_REPORT.md`](../data/benchmarks/RECALL_REPORT.md). Gate: `acg recall-report --check` (see [QUERY.md](QUERY.md)).

## Non-goals

Opaque hosted rerankers, blended scores without decomposition, or automatic API keys in the default CLI path.
