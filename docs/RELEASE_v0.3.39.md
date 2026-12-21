# Release v0.3.39 — release-train bench + MCP history

## Highlights

- **Twelfth fixture** `release-train` — canary release gate scenario (`examples/benchmark/release-train.jsonl`); manifest + discover profile.
- **Portfolio golden** **`total_tasks`: 36** (12 profiles, 1:1 bench manifest); `published_metrics.json` refreshed.
- **MCP** `contextgraph_history` — full events/revisions JSON (parity with CLI `acg history` and HTTP `/v1/history`).

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.39`.

Sync TraceBench `examples/acg/summary-portfolio.json` before tagging.