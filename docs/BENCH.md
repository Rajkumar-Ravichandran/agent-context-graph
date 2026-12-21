# Local benchmarks

Reproduce with:

```bash
acg bench
```

## `acg-sketch-context-recall` (checked in 2026-12-21)

Fixture: `examples/sketch/nodes.jsonl` · task: `payments auth middleware` · depth: 2

| Mode | recall@gold (3 IDs) | nodes returned |
|------|---------------------|----------------|
| FTS + graph | **1.0** | 5 |
| + hybrid embedding (`acg-hash-v1`) | **1.0** | 5 |

Gold IDs: `function:auth-middleware`, `service:checkout-api`, `team:payments`.

Gate in CI: `tests/bench/` requires recall ≥ 0.66 per fixture.

## `decision-chain` fixture

```bash
acg bench   # includes all_fixtures.decision-chain
```

Task: `rollback oncall api gateway` · namespace: `bench` · gold: decision, doc, entity nodes.