# ACG plan (summary)

**Authoritative roadmap:** [docs/ROADMAP.md](ROADMAP.md) — phases A–HO + **Phase F+ strategy** (Q1–Q4).

## Current focus (post–Phase F+)

Phase F+ tracks **Q1–Q4** are shipped ([ROADMAP.md](ROADMAP.md)). Eval spine: **52** manifest fixtures, **156-task** discover, scale/props tiers opt-in. **Do not grow manifest cardinality by default** ([RELEASE_DISCIPLINE.md](RELEASE_DISCIPLINE.md)).

| Ops | Command |
|-----|---------|
| Fast F+ gates | `./scripts/phase_f_plus_acceptance.sh` |
| Full local checks | `./scripts/ci_smoke.sh` |
| Tag cut | `./scripts/tag_release_checklist.sh` (F+ acceptance then `ci_smoke`) |
| Hybrid BYO bench | `acg bench --include-props-embedding`; tier in [`RECALL_REPORT.md`](../data/benchmarks/RECALL_REPORT.md) |
| Hub sync | [HUB_SYNC.md](HUB_SYNC.md) on `v*` tags |

Ship rhythm: **primitives and operability** (gates, recall publication, generator tooling), not version-per-ladder unless a new eval primitive is intentional.

## Baseline capabilities (unchanged)

- Published recall: default + scale + props JSON checked locally ([`check_bench_report.py`](../eval/check_bench_report.py)).
- Portfolio: `export-discover --portfolio` + TraceBench/KGA upstream ([PORTFOLIO_UPSTREAM.md](PORTFOLIO_UPSTREAM.md)).
- Primitives: [PRIMITIVES.md](PRIMITIVES.md) · Eval map: [EVAL_SPINE.md](EVAL_SPINE.md).

## Non-goals

Distributed graph engines, managed-cloud lock-in, opaque ontology crawlers, forbidden vendor engine naming — [COMPARISON.md](COMPARISON.md).
