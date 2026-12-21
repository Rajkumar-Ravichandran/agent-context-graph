# ACG plan (summary)

**Authoritative roadmap:** [docs/ROADMAP.md](ROADMAP.md) — phases A–AO, execution log, maintenance table (AD–AM).

## Current (v0.3.28+)

- **Seven default** bench fixtures + **scale** + **props_embedding** tiers; FTS-only fast path: `--fts-only`.
- Published recall: default + scale + props JSON gated in CI via [`check_bench_report.py`](../eval/check_bench_report.py) (`bench-scale`, `bench-props` jobs).
- Portfolio: **27-task** `export-discover --portfolio` (props + scale `synthetic-hub-60` profiles); upstream parity [PORTFOLIO_UPSTREAM.md](PORTFOLIO_UPSTREAM.md); `portfolio-upstream` workflow on **`v*` tags**.
- Release ops: [`tag_release_checklist.sh`](../scripts/tag_release_checklist.sh), [HUB_SYNC.md](HUB_SYNC.md), [CI.md](CI.md) (ci / publish / portfolio-upstream).
- Primitives: [PRIMITIVES.md](PRIMITIVES.md).
- Eval spine map: [EVAL_SPINE.md](EVAL_SPINE.md).

## Non-goals

Distributed graph engines, managed-cloud lock-in, opaque ontology crawlers, forbidden vendor engine naming in docs — see [COMPARISON.md](COMPARISON.md).