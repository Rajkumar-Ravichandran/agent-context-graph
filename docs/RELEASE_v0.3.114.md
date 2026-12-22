# Release v0.3.114 — Recall gate HTTP/MCP parity

## Highlights

- **`check_published_recall_payload`** in `acg.recall_report` — single helper for CLI `--check`, HTTP, and MCP.
- **`GET /v1/recall/check`** — no namespace; returns `recall_ok` and multi-tier rollup JSON.
- **`contextgraph_recall_check`** MCP tool — same payload as CLI/HTTP.
- **`eval_spine_checks.sh`** runs `acg recall-report --check`.

Tests: `tests/test_http_recall_check.py`, MCP.md parity updated.

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.114`.