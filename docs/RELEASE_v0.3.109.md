# Release v0.3.109 — Published recall ops (multi-tier)

## Highlights

- **Q2 completion** — [`data/benchmarks/RECALL_REPORT.md`](../data/benchmarks/RECALL_REPORT.md) pins default + scale + props_embedding recalls (FTS + hybrid where applicable).
- **`eval/check_published_recall_report.py`** — fails CI when any fixture is below its `baselines*.json` floor or the markdown report is stale.
- **`publish_recall_report.py`** — rolls up all three `published_metrics*.json` files; per-fixture floors from baselines (not a flat 0.66).
- **`policy_ladder.PRESETS`** — lazy-loaded at first access (no import-time manifest scan).

Note: **`v0.3.108`** was tagged on the wrong commit; **v0.3.109** is the canonical release for this work.

Regenerate report:

```bash
python eval/publish_recall_report.py --format markdown
```

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.109`.