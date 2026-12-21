# Release v0.3.33 — portfolio ↔ manifest closure

December 2026 · Apache-2.0

## Highlights

- **Discover = bench manifest** — `check_discover_portfolio_profiles.py` requires discover profiles to match **all** manifest fixtures (default + scale + props), one each.
- **`min_recall_at_gold`** — discover profiles doc must match every `published_metrics*.json` file.
- **HTTP FTS fusion** — `/v1/context` without hybrid equals `build_context` (parity with hybrid path from v0.3.31).

Task count unchanged (**30**).

## Verify

```bash
pytest tests/test_manifest_discover_bijection.py tests/test_http_context_fusion.py -q
python eval/check_discover_portfolio_profiles.py
```

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.33`.