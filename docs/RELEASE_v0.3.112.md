# Release v0.3.112 — Metrics refresh ↔ recall report coupling

## Highlights

- **`eval/refresh_published_metrics.py`** — after validating written `published_metrics*.json`, refreshes [`RECALL_REPORT.md`](../data/benchmarks/RECALL_REPORT.md) and runs `check_published_recall_report.py`.
- **`--skip-recall-report`** — opt out when touching metrics JSON only in a scripted flow.

Maintainers refreshing hybrid/default recalls should no longer forget the pinned markdown gate.

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.112`.