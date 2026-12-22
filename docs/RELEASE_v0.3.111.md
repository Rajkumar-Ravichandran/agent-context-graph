# Release v0.3.111 — `acg recall-report` (published metrics primitive)

## Highlights

- **`acg recall-report`** — same multi-tier rollup as `eval/publish_recall_report.py` (`--format json|markdown`, optional `--metrics`, `--out`).
- **`acg.recall_report`** — library module used by eval scripts and CLI (no duplicated report logic).
- **`tests/test_cli_recall_report.py`** — CLI JSON parity with eval script.

```bash
acg recall-report --format json
acg recall-report --format markdown   # refresh data/benchmarks/RECALL_REPORT.md
```

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.111`.