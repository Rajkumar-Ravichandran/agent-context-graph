# Release v0.3.121 — Portfolio hub sync helper

## Highlights

- **`scripts/sync_hub_companion_version.py`** — reads `pyproject.toml` and bumps agent-context-graph `**vX.Y.Z**` in local `PORTFOLIO_INDEX.md` + `EVAL_STACK.md` (`HUB_ROOT` / `--hub-root`).
- **`tests/test_publish_workflow_parity.py`** — locks **`publish.yml`** to **`build_wheel_smoke.sh`** (recall wheel gate + packaged pytest).
- [HUB_SYNC.md](HUB_SYNC.md) + tag checklist updated.

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.121`.