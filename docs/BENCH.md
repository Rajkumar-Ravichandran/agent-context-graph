# Local benchmarks

Fixtures: [`data/benchmarks/manifest.json`](../data/benchmarks/manifest.json) · frozen recall floors: [`baselines.json`](../data/benchmarks/baselines.json) · published snapshot: [`published_metrics.json`](../data/benchmarks/published_metrics.json) (CI-gated).

```bash
acg bench
pytest tests/test_bench_manifest.py tests/test_bench_baselines.py tests/test_published_metrics.py -q
```

Refresh the published snapshot after intentional recall changes:

```bash
python eval/refresh_published_metrics.py
python eval/refresh_published_metrics.py --include-scale   # scale tier only
```

Scale tier snapshot: [`published_metrics_scale.json`](../data/benchmarks/published_metrics_scale.json).

## Published recall@gold (2026-12-21)

| Fixture | Gold IDs | recall@gold (FTS+graph) | Nodes returned | Task |
|---------|----------|-------------------------|----------------|------|
| `auth-middleware` | 3 | **1.0** | 5 | payments auth middleware |
| `decision-chain` | 3 | **1.0** | 5 | rollback oncall api gateway |
| `multi-tenant` | 3 | **1.0** | 4 | gateway rate limit runbook |
| `service-mesh` | 4 | **1.0** | 6 | checkout latency observability trace |
| `incident-ladder` | 4 | **1.0** | 10 | fraud detection oncall pipeline |
| `data-platform-stress` | 4 | **1.0** | 10 | lineage catalog oncall runbook backfill |
| `synthetic-hub-40` | 5 | **1.0** | 12 | oncall service hub runbook policy trace |

**Hybrid embedding (`acg-hash-v1`):** every fixture has `fixtures_hybrid_embedding` rows in [`published_metrics.json`](../data/benchmarks/published_metrics.json) (schema v2); all **1.0** as of 2026-12-21. Sketch-only column: `acg bench` → `with_embedding`.

**Gate:** `min_recall_at_gold` **0.66** per fixture; `published_metrics.json` must match live `acg bench` in pytest.

## Fixture notes

### `auth-middleware`

Gold: `function:auth-middleware`, `service:checkout-api`, `team:payments`.

### `multi-tenant`

One JSONL with `tenant-a` and `tenant-b` (`multi_namespace: true`). Bench queries **tenant-a** only.

### `decision-chain`

Namespace `bench` — decision / doc / entity chain for rollback and oncall vocabulary.

### `service-mesh`

~12 nodes with HR/inventory distractors; exercises larger graph recall.

### `incident-ladder`

22 nodes (fraud/payments/mobile distractors); exercises recall on a denser platform graph.

### `data-platform-stress`

33 nodes (data-platform distractors); stress-tests FTS+graph and hybrid embedding recall gates.

### `synthetic-hub-40` (generator)

**40 nodes** from `scripts/generate_synthetic_bench.py` (`src/acg/synthetic_bench.py`). Regenerate:

```bash
python scripts/generate_synthetic_bench.py \
  --out examples/benchmark/synthetic-hub-40.jsonl \
  --distractor-entities 30 --distractor-knowledge 5 --seed 40 \
  --print-manifest
python eval/refresh_published_metrics.py
```

`tests/test_synthetic_bench.py` asserts the checked-in JSONL matches the generator output.

**Scale tier (opt-in):** `synthetic-hub-60` / `synthetic-hub-100` (`tier: scale` in manifest). Run:

```bash
acg bench --include-scale
# or: ACG_BENCH_INCLUDE_SCALE=1 pytest tests/test_scale_fixtures.py -q
```

Presets: `python scripts/generate_synthetic_bench.py --preset hub-60 --out examples/benchmark/synthetic-hub-60.jsonl --tier scale`

## Discover portfolio

Multi-fixture portable summary (7 default bench profiles, **21** tasks; scale synthetics opt-in for `acg bench` only): [`examples/discover/summary-portfolio.json`](../examples/discover/summary-portfolio.json) via `acg export-discover --portfolio` — see [TRACE_BENCH.md](TRACE_BENCH.md).