# Release v0.3.49 — scale baselines + MCP ingest parity

## Highlights

- **`baselines_scale.json`** — recall floors for all **3** scale-tier fixtures (`synthetic-hub-60/80/100` at **1.0**).
- **`tests/test_baselines_scale_manifest.py`** + **`tests/test_bench_baselines_scale.py`** — scale bijection + live bench regression gate.
- **`tests/test_mcp_ingest_batch.py`** — documents `contextgraph_ingest_batch` JSON path.
- Portfolio hub docs refreshed to **v0.3.48** / **42-task** discover (local `github-portfolio/`).

Portfolio task count unchanged (**42**).

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.49`.