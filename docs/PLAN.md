# ACG plan (summary)

**Authoritative roadmap:** [docs/ROADMAP.md](ROADMAP.md) — phases A–HO + **Phase F+ strategy** (Q1–Q4).

## Current focus (Phase F+)

Eval spine and portfolio parity are in place (50+ fixtures, scale opt-in). **Do not grow manifest cardinality by default.**

| Track | What | Why |
|-------|------|-----|
| Q1 | Need-graph evidence gate (CLI/HTTP/MCP) | Agents and CI can verify TraceBench evidence without exporting discover JSON |
| Q2 | `RECALL_REPORT.md` + generators | Multi-tier hub/release recall from `published_metrics*.json` + `baselines*.json` |
| Q3 | Policy ladder generator | 24 JSONL-derived presets; `unregistered_policy_ladders: 0` in CI |
| Q4 | Scale discipline | `release_policy.json` caps; opt-in `ALLOW_*_BUMP` for fixture growth |

**Post–F+ ops:** pinned multi-tier recall (`RECALL_REPORT.md` + `check_published_recall_report.py`); hub sync per [HUB_SYNC.md](HUB_SYNC.md) on tags.

Ship rhythm: **feature phases** (Q1–Q4) with pytest + `ci_smoke`; avoid version-per-ladder releases unless a fixture encodes a new eval primitive.

## Baseline capabilities (unchanged)

- Published recall: default + scale + props JSON gated in CI ([`check_bench_report.py`](../eval/check_bench_report.py)).
- Portfolio: `export-discover --portfolio` + TraceBench/KGA upstream ([PORTFOLIO_UPSTREAM.md](PORTFOLIO_UPSTREAM.md)).
- Primitives: [PRIMITIVES.md](PRIMITIVES.md) · Eval map: [EVAL_SPINE.md](EVAL_SPINE.md).

## Non-goals

Distributed graph engines, managed-cloud lock-in, opaque ontology crawlers, forbidden vendor engine naming — [COMPARISON.md](COMPARISON.md).