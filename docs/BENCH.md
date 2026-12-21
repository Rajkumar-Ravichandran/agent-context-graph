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

Gate in CI: `tests/bench/` requires recall ≥ 0.66 per fixture.

## `multi-tenant` fixture

One JSONL with `tenant-a` and `tenant-b` rows (`multi_namespace: true` in manifest). Bench queries **tenant-a** only; gold recall must not pull tenant-b nodes.

## `decision-chain` fixture

```bash
acg bench   # includes all_fixtures.decision-chain
```

Task: `rollback oncall api gateway` · namespace: `bench` · gold: decision, doc, entity nodes.