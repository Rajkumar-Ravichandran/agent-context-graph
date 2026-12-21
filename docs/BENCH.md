# Local benchmarks

Fixtures are declared in [`data/benchmarks/manifest.json`](../data/benchmarks/manifest.json) (`min_recall_at_gold`: 0.66).

Reproduce with:

```bash
acg bench
pytest tests/test_bench_manifest.py -q
```

## `acg-sketch-context-recall` (checked in 2026-12-21)

Fixture: `examples/sketch/nodes.jsonl` · task: `payments auth middleware` · depth: 2

| Mode | recall@gold (3 IDs) | nodes returned |
|------|---------------------|----------------|
| FTS + graph | **1.0** | 5 |
| + hybrid embedding (`acg-hash-v1`) | **1.0** | 5 |

Gold IDs: `function:auth-middleware`, `service:checkout-api`, `team:payments`.

Gate in CI: `pytest` (`test_bench_manifest.py`, `test_bench_baselines.py`) requires recall ≥ `min_recall_at_gold` (0.66) and frozen floors in [`data/benchmarks/baselines.json`](../data/benchmarks/baselines.json).

## `multi-tenant` fixture

One JSONL with `tenant-a` and `tenant-b` rows (`multi_namespace: true` in manifest). Bench queries **tenant-a** only; gold recall must not pull tenant-b nodes.

## `decision-chain` fixture

```bash
acg bench   # includes all_fixtures.decision-chain
```

Task: `rollback oncall api gateway` · namespace: `bench` · gold: decision, doc, entity nodes.

## `service-mesh` fixture

~12 nodes with distractors (HR, inventory, unrelated traces). Task: `checkout latency observability trace` · **recall@gold = 1.0** (4/4) as of 2026-12-21.