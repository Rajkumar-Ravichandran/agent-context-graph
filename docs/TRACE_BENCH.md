# TraceBench integration

Export a need-graph fixture for context-benchmark style gates:

```bash
acg export-tracebench \
  --db ./acg-demo.db \
  --namespace demo \
  --benchmark-id acg-agent-context-v1 \
  --case-id auth-middleware-blast \
  --from function:auth-middleware \
  --evidence service:checkout-api \
  --evidence team:payments \
  --out /tmp/acg-need-graph.json
```

Use with [TraceBench](https://github.com/Rajkumar-Ravichandran/TraceBench) `context-benchmark` when pairing warehouse or agent memory regression tests.

## Discover import (portfolio smoke)

```bash
acg export-discover --db ./acg-demo.db --out /tmp/acg-summary.json
tracebench acg-discover-import /tmp/acg-summary.json --json-out /tmp/acg-audit.json
```

Multi-fixture portfolio roll-up (all bench profiles + per-fixture need graphs):

```bash
acg export-discover --portfolio --db ./acg-portfolio.db --out /tmp/acg-portfolio.json
python eval/validate_discover_summary.py /tmp/acg-portfolio.json
```

Or: `python eval/build_portfolio_discover_summary.py` (sketch) / `--portfolio` (all fixtures). Checked-in golden: [`examples/discover/summary-portfolio.json`](../examples/discover/summary-portfolio.json) — local checks enforce freshness via `python eval/check_discover_portfolio_golden.py`. When changing profiles, follow [PORTFOLIO_UPSTREAM.md](PORTFOLIO_UPSTREAM.md). TraceBench sketch: `examples/acg/summary-sketch.json`.
