# Release v0.3.22 — HTTP hybrid embedding parity

December 2026 · Apache-2.0

## Highlights

- **`GET /v1/context?hybrid_embedding=true`** — same optional fusion channel as `acg context --hybrid-embedding` (local `acg-hash-v1` vectors).
- OpenAPI + [QUERY.md](QUERY.md) updated; HTTP regression test in `test_http_context_fusion.py`.

## Verify

```bash
pytest tests/test_http_context_fusion.py tests/test_openapi.py -q
```

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.22`.