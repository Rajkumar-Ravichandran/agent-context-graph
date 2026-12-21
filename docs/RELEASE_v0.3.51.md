# Release v0.3.51 — hybrid baselines + MCP temporal summary

## Highlights

- **`tests/test_bench_baselines_hybrid.py`** — applies existing `baselines*.json` floors to `acg-hash-v1` / props hybrid recall per manifest tier.
- **`tests/test_mcp_temporal.py`** — gates `contextgraph_temporal_summary` JSON shape vs `temporal_summary_text`.
- **PRIMITIVES** / **EVAL_SPINE** / **BENCH.md** updated.

Portfolio unchanged (**42** tasks).

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.51`.