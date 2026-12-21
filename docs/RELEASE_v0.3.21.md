# Release v0.3.21 — fusion contract gates

December 2026 · Apache-2.0

## Highlights

- **`tests/test_context_fusion_contract.py`** — `combined` score must match published `weights` (FTS + graph + optional embedding).
- **`tests/test_http_context_fusion.py`** — HTTP `GET /v1/context` exposes the same fusion payload shape.
- **`check_published_metrics_files.py`** — `fixtures` and `fixtures_hybrid_embedding` must share fixture IDs; hybrid rows require `use_embedding: true`.

Bench recalls and discover portfolio task count unchanged from **v0.3.20**.

## Verify

```bash
pytest tests/test_context_fusion_contract.py tests/test_http_context_fusion.py -q
./scripts/ci_smoke.sh
```

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.21`.