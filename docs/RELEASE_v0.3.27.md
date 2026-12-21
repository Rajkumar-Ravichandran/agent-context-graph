# Release v0.3.27 — 24-task discover portfolio

December 2026 · Apache-2.0

## Highlights

- **Eighth discover profile** — `auth-middleware-props-supplied` (props embedding bench tier).
- Portfolio golden **`total_tasks`: 24** (`examples/discover/summary-portfolio.json`).
- **`discover_export`** — honors manifest `embedding_provider` during embedding recall tasks (`props-supplied-v1`).

### Upstream sync

Merge matching **`summary-portfolio.json`** into TraceBench `examples/acg/` before expecting green **`portfolio-upstream`** on tags (see [PORTFOLIO_UPSTREAM.md](PORTFOLIO_UPSTREAM.md)).

## Verify

```bash
pytest tests/test_discover_portfolio.py -q
python eval/check_discover_portfolio_golden.py
```

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.27`.