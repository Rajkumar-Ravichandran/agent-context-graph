# Release v0.3.35 — TraceBench golden JSON parity

December 2026 · Apache-2.0

## Highlights

- **`check_portfolio_upstream.py`** — when TraceBench `summary-portfolio.json` is checked, it must equal ACG `examples/discover/summary-portfolio.json` (not task count alone). Tag workflow **`portfolio-upstream`** enforces this on every release.
- **HTTP primitive** — `GET /v1/node` covered by `tests/test_http_node.py` + OpenAPI route guard.

Task count unchanged (**30**). Ensure TraceBench `examples/acg/summary-portfolio.json` on `main` matches ACG golden before tagging.

## Verify

```bash
python eval/check_portfolio_upstream.py --require-tracebench --tracebench-summary /path/to/TraceBench/examples/acg/summary-portfolio.json
pytest tests/test_http_node.py -q
```

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.35`.