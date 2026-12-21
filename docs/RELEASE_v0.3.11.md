# Release v0.3.11 — portfolio eval spine

Apache-2.0 · local-first agent context graph · December 2026

## Highlights

- **7 default bench fixtures** + **scale tier** (`synthetic-hub-60`, `synthetic-hub-100`) via `acg bench --include-scale`
- **21-task** portable discover portfolio: `acg export-discover --portfolio` → TraceBench `acg-discover-import`
- **Published recall**: `data/benchmarks/published_metrics.json` (schema v2, hybrid embedding rows) + optional `published_metrics_scale.json`
- **CI gates**: pytest (36), `acg bench` artifact, discover validators, portfolio golden drift, forbidden naming policy
- **Review-grade primitives**: validation, namespace isolation, explicit fusion, temporal revisions — [PRIMITIVES.md](PRIMITIVES.md)

## Roadmap phases (A–S)

| Phase | Theme |
|-------|--------|
| A–E | FTS, `acg context`, temporal ledger, schemas, HTTP/MCP/bundle |
| F–I | `acg bench`, hybrid embeddings, TraceBench discover, manifest CI |
| J–K | Multi-fixture discover, stress benches, TraceBench portfolio sketch |
| L–P | Scale synthetics, 21-profile discover, synthetic generator |
| Q–R | Discover/manifest parity, scale metrics, portfolio golden drift |
| S | Hub sync playbook, naming policy CI |

Full log: [ROADMAP.md](ROADMAP.md).

## Upgrade

```bash
pip install -e ".[dev]"
pytest -q
acg bench
acg export-discover --portfolio --db /tmp/p.db --out /tmp/portfolio.json
python eval/validate_discover_summary.py /tmp/portfolio.json
```

## Integrations

- TraceBench: `examples/acg/summary-sketch.json`, `examples/acg/summary-portfolio.json`
- KGA: `eval/build_acg_discover_summary.py` (`--portfolio` with `ACG_REPO` or installed ACG)

## Non-goals

No required cloud, no forbidden vendor product naming in docs/sources ([COMPARISON.md](COMPARISON.md)).