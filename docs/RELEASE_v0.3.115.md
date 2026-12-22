# Release v0.3.115 — Recall CLI gate in CI smoke

## Highlights

- **`scripts/ci_smoke.sh`** and **`.github/workflows/ci.yml`** run `acg recall-report --check` after `check_published_recall_report.py`.
- **`tests/test_ci_smoke_parity.py`** guards drift; **QUERY.md** parity test documents recall + need-graph surfaces.

No fixture or metrics file changes.

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.115`.