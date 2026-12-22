# Release v0.3.119 — Wheel sync hygiene

## Highlights

- **`refresh_published_metrics.py --skip-recall-report`** still runs `_sync_packaged_published_benchmarks()` so wheel data stays aligned with JSON writes.
- **`phase_f_plus_acceptance.sh`** and **`eval_spine_checks.sh`** include `check_packaged_published_benchmarks.py`.

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.119`.