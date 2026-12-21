# Release v0.3.36 — HTTP search/traverse parity + doc version gates

December 2026 · Apache-2.0

## Highlights

- **HTTP primitives** — `GET /v1/search` and `/v1/traverse` match `store.search_fts` and `traverse()` (`test_http_search_traverse.py`).
- **Version parity** — `docs/openapi.yaml` `info.version` and README Status line track package `__version__` (pytest guards).
- **Golden checker** — `check_discover_portfolio_golden.py` rejects live exports with `failed_tasks > 0` or `acg_verified: false`.

Portfolio task count unchanged (**30**).

## Verify

```bash
pytest tests/test_http_search_traverse.py tests/test_openapi.py tests/test_readme_version_parity.py -q
```

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.36`.