# Release v0.3.32 — hybrid published metrics ↔ discover linkage

December 2026 · Apache-2.0

## Highlights

- **`check_discover_portfolio_profiles.py`** — each portfolio fixture must have FTS **and** `fixtures_hybrid_embedding` rows in the matching published_metrics tier; props profiles require `embedding_provider: props-supplied-v1`.
- **MCP fusion tests** — FTS + hybrid payloads round-trip equal to `build_context`.
- **`test_query_md_parity`** — QUERY.md documents CLI, HTTP, and MCP hybrid entrypoints.

Portfolio task count unchanged (**30**).

## Verify

```bash
python eval/check_discover_portfolio_profiles.py
pytest tests/test_mcp_context_fusion.py tests/test_query_md_parity.py -q
```

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.32`.