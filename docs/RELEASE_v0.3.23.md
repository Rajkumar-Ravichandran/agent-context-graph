# Release v0.3.23 — primitives + published metrics shape

December 2026 · Apache-2.0

## Highlights

- **Temporal:** `as-of` revision regression (`test_temporal.py`) — reads snapshot, not live overwrite.
- **Published metrics checker:** props tier metadata; default `published_metrics.json` must include `fixtures_hybrid_embedding` + `sketch_with_embedding`.
- **MCP:** fusion shape test when `mcp` extra is installed.

Bench recalls and discover scope unchanged from **v0.3.22**.

## Verify

```bash
./scripts/eval_spine_checks.sh
pytest -q
```

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.23`.