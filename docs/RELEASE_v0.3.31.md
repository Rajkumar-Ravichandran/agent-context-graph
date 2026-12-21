# Release v0.3.31 — fusion access parity + metrics linkage

December 2026 · Apache-2.0

## Highlights

- **Review-grade fusion** — `acg context` CLI JSON matches `build_context` (FTS + hybrid); HTTP `/v1/context?hybrid_embedding=true` matches in-process fusion.
- **Discover ↔ bench** — `check_discover_portfolio_profiles.py` requires each portfolio fixture id in the correct `published_metrics` tier file (default / scale / props).
- **QUERY.md** — documents MCP `hybrid_embedding` on `contextgraph_context`.

Portfolio task count unchanged (**30**).

## Verify

```bash
pytest tests/test_cli_context_fusion.py tests/test_http_context_fusion.py -q
python eval/check_discover_portfolio_profiles.py
```

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.31`.