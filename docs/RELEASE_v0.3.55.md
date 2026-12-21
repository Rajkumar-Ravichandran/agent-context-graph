# Release v0.3.55 — synthetic-hub-120 scale + MCP doc parity

## Highlights

- **Scale fixture** `synthetic-hub-120` (~110 nodes, seed 120) + discover profile (`portfolio_namespace: synth-hub-120`); portfolio **`total_tasks`: 51** (17 profiles).
- **`baselines_scale.json`** + **`published_metrics_scale.json`** extended; `refresh_published_metrics.py` derives scale ids from manifest (no hardcoded hub list).
- **`tests/test_mcp_md_parity.py`** — every [MCP.md](MCP.md) tool has a pytest parity reference.
- **Preset** `hub-120` in `synthetic_bench.PRESETS`.

Default-tier bench count unchanged (**12** fixtures).

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.55`.