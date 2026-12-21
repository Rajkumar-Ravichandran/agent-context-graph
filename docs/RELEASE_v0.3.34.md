# Release v0.3.34 — props portfolio namespace isolation

December 2026 · Apache-2.0

## Highlights

- **Props discover profile** — `portfolio_namespace: demo-props-supplied` so props-supplied bench vectors do not overwrite sketch `auth-middleware` nodes in namespace `demo`.
- **Profile checker** — `props_embedding` profiles must declare `portfolio_namespace`.
- Golden `summary-portfolio.json` refreshed (still **30** tasks, `failed_tasks: 0`).

Sync TraceBench `examples/acg/summary-portfolio.json` before expecting green **`portfolio-upstream`** on tags.

## Verify

```bash
pytest tests/test_discover_portfolio_namespace.py -q
python eval/check_discover_portfolio_profiles.py
```

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.34`.