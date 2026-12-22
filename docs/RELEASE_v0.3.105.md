# Release v0.3.105 — Phase F+ strategy (evidence gate + recall report)

## Highlights

- **Need-graph evidence gate (Q1)** — `acg need-graph check`, `GET /v1/need-graph/check`, MCP `contextgraph_need_graph_check`; discover portfolio export reuses `check_need_graph_evidence`.
- **Published recall report (Q2)** — `python eval/publish_recall_report.py` (markdown or json) from [`published_metrics.json`](../data/benchmarks/published_metrics.json).
- **ROADMAP / PLAN** — Phase F+ strategy: freeze default fixture treadmill; prioritize primitives Q3–Q4 next.

Includes pending **privileged-session-ladder** (32nd default) portfolio bump if not already on `main`; verify tag CI + TraceBench golden sync.

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.105`.