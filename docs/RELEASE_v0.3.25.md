# Release v0.3.25 — published metrics maintainer gates

December 2026 · Apache-2.0

## Highlights

- **`check_published_metrics_files`** — `gold_count` / `min_recall_at_gold` vs bench manifest (Phase BK).
- **`ci_smoke.sh`** — runs published-metrics sanity before bench gates.
- **`refresh_published_metrics.py`** — validates written JSON via `check_published_metrics_files` before exit.

Recall values unchanged unless maintainers intentionally refresh snapshots.

## Verify

```bash
./scripts/ci_smoke.sh
python eval/refresh_published_metrics.py
```

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.25`.