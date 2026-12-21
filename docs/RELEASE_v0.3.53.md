# Release v0.3.53 — eval spine baselines checker

## Highlights

- **`eval/check_baselines_tiers.py`** — verifies `baselines.json`, `baselines_scale.json`, and `baselines_props.json` bijection with manifest tiers (floors ≥ `min_recall_at_gold`); wired into `eval_spine_checks.sh`.
- **`tests/test_check_baselines_tiers.py`** + QUERY.md parity cites `contextgraph_temporal_summary`.

Portfolio unchanged (**45** tasks).

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.53`.