# Release v0.3.113 — `acg recall-report --check`

## Highlights

- **`acg recall-report --check`** — agent/CI gate: prints JSON with `recall_ok` and exits **1** when any tier/fixture is below its `baselines*.json` floor (symmetry with `acg need-graph check`).
- Tag checklist reminds maintainers to run `--check` before shipping.

```bash
acg recall-report --check
```

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.113`.