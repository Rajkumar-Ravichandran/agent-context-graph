# Release v0.3.118 — Packaged published recall metrics (wheel)

## Highlights

- **`src/acg/published_benchmarks/`** — ships `published_metrics*.json`, `baselines*.json`, and `RECALL_REPORT.md` in the wheel (`pyproject.toml` `package-data`).
- **`acg.recall_report.bench_dir`** — uses repo `data/benchmarks/` when developing, else packaged bundle (pip install without clone).
- **`eval/check_packaged_published_benchmarks.py`** — CI + `ci_smoke`; `refresh_published_metrics.py` syncs the bundle after recall refresh.

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.118`.