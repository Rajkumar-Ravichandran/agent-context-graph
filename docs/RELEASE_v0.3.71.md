# Release v0.3.71 — props-supplied hybrid HTTP/MCP parity

## Highlights

- **`tests/test_http_props_supplied_hybrid.py`** — `GET /v1/context?hybrid_embedding=true` on ingested `auth-middleware-props-supplied` matches `build_context` with `ACG_EMBEDDING_PROVIDER=props-supplied-v1`.
- **`tests/test_mcp_props_supplied_hybrid.py`** — same for MCP `contextgraph_context` JSON path (sketch-only hybrid tests used hash embeddings).

Portfolio unchanged (**75** tasks). Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.71`.