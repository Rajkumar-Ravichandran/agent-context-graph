# ACG plan (summary)

**Authoritative roadmap:** [docs/ROADMAP.md](ROADMAP.md) — phases A–X, execution log, acceptance checks.

## Current (v0.3.13+)

- **Seven default** bench fixtures + **scale tier** synthetics (`tier: scale`, `acg bench --include-scale`).
- Published recall: [`published_metrics.json`](../data/benchmarks/published_metrics.json) pinned in CI via [`eval/check_bench_report.py`](../eval/check_bench_report.py); scale job uses [`published_metrics_scale.json`](../data/benchmarks/published_metrics_scale.json).
- Portfolio: **21-task** `acg export-discover --portfolio` → TraceBench `acg-discover-import`.
- Primitives: validation, namespaces, explicit hybrid fusion, temporal revisions — [PRIMITIVES.md](PRIMITIVES.md).

## Non-goals

Distributed graph engines, managed-cloud lock-in, opaque ontology crawlers, forbidden vendor engine naming in docs — see [COMPARISON.md](COMPARISON.md).