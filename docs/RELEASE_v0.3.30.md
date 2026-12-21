# Release v0.3.30 — discover eval/doc hardening

December 2026 · Apache-2.0

## Highlights

- **`check_discover_portfolio_profiles.py`** — scale-tier profiles must use unique `portfolio_namespace` distinct from bench `namespace`.
- **Doc parity** — `BENCH.md` discover section matches **30-task** / **10-profile** portfolio; `test_bench_md_discover_parity`.
- **Hybrid discover** — `test_discover_props_embedding_task` locks props-supplied embedding recall success in golden.

No change to portfolio task count (stays **30**).

## Verify

```bash
pytest tests/test_bench_md_parity.py tests/test_discover_props_embedding_task.py -q
python eval/check_discover_portfolio_profiles.py
```

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.30`.