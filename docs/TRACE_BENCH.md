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

Or: `python eval/build_portfolio_discover_summary.py`. Sketch checked into TraceBench: `examples/acg/summary-sketch.json`.