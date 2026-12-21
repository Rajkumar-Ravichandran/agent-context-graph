# Release v0.3.62 — ladder temporal eval gate

## Highlights

- **`eval/check_manifest_ladder_temporal.py`** — all nine `*-ladder` bench fixtures must expose `valid_from` on `need_graph.start_id`; ingest + as-of before/at verified without pytest in CI.
- Wired into **GitHub Actions `ci`**, [`ci_smoke.sh`](../scripts/ci_smoke.sh), and [`eval_spine_checks.sh`](../scripts/eval_spine_checks.sh).
- [PRIMITIVES.md](PRIMITIVES.md) and [EVAL_SPINE.md](EVAL_SPINE.md) document the review-grade temporal honesty check.

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.62`.