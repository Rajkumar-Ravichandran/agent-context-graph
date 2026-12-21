# Release v0.3.29 — 30-task scale-complete discover portfolio

December 2026 · Apache-2.0

## Highlights

- **Tenth discover profile** — `synthetic-hub-100` (second scale tier fixture).
- Portfolio golden **`total_tasks`: 30** (all manifest scale tiers in discover export).
- **`check_discover_portfolio_profiles.py`** — CI gate that golden `task_results` / `fixture_need_graphs` match `discover_profiles.json`.

## Verify

```bash
pytest tests/test_discover_portfolio.py tests/test_check_discover_portfolio_profiles.py -q
python eval/check_discover_portfolio_profiles.py
```

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.29`.