# Release v0.3.17 — eval spine consolidation

December 2026 · Apache-2.0

## Highlights

- **[EVAL_SPINE.md](EVAL_SPINE.md)** — one-page map of bench, discover, policy, and release gates.
- **`scripts/eval_spine_checks.sh`** — fast local discover/naming checks without full bench.
- Doc drift tests: BENCH.md table ↔ `published_metrics`; eval spine linked paths exist; OpenAPI YAML smoke test.

No change to default bench fixture set or **21-task** discover portfolio scope.

## Verify

```bash
./scripts/ci_smoke.sh
./scripts/eval_spine_checks.sh
```

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v*` — see [RELEASE_v0.3.16.md](RELEASE_v0.3.16.md).