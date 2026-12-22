# Release v0.3.120 — Recall MCP parity + wheel publish gate

## Highlights

- **`tests/test_mcp_recall_check.py`** — locks `contextgraph_recall_check` to the same `check_published_recall_payload()` path as CLI/HTTP; included in **`phase_f_plus_acceptance.sh`** and MCP.md parity map.
- **Publish workflow** and **`build_wheel_smoke.sh`** run **`acg recall-report --check`** after `pip install` of the built wheel.

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.120`.