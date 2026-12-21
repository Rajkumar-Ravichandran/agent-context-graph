# Release v0.3.28 — 27-task scale discover portfolio

December 2026 · Apache-2.0

## Highlights

- **Ninth discover profile** — `synthetic-hub-60` (bench scale tier).
- Portfolio golden **`total_tasks`: 27** (`examples/discover/summary-portfolio.json`).
- **`portfolio_namespace`** — optional profile field remaps ingest/query namespace so scale graphs do not clobber `synthetic-hub-40` in the shared portfolio DB.

### Upstream sync

Update TraceBench `examples/acg/summary-portfolio.json` before expecting green **`portfolio-upstream`** on tags ([PORTFOLIO_UPSTREAM.md](PORTFOLIO_UPSTREAM.md)).

## Verify

```bash
pytest tests/test_discover_portfolio.py tests/test_discover_portfolio_namespace.py -q
python eval/check_discover_portfolio_golden.py
```

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.28`.