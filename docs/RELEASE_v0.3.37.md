# Release v0.3.37 — scale hub-80 discover portfolio

## Highlights

- **Eleventh fixture** `synthetic-hub-80` — scale preset (`hub-80`), manifest + `examples/benchmark/synthetic-hub-80.jsonl`.
- **Discover** profile with `portfolio_namespace: synth-hub-80`; portfolio golden **`total_tasks`: 33** (1:1 bench manifest).
- **`published_metrics_scale.json`** includes all three scale fixtures; `refresh_published_metrics.py --include-scale` aligned.

## Eval / CI

No change to default tier gates. Scale tier recall gates cover hub-60/80/100.

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.37`.

Sync TraceBench `examples/acg/summary-portfolio.json` to ACG golden before tagging.