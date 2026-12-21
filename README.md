# Agent Context Graph (ACG)

**Local-first knowledge graphs for AI agents** — decisions, traces, docs, relationships, memories, and knowledge with **temporal awareness**, exposed via CLI and MCP. Built for engineers who want production-grade *agent context* patterns without managed-cloud lock-in, source-available engine forks, or opaque ontology models.

**ACG optimizes for deterministic, eval-gated context** you can run on a laptop, version in git, and wire into [TraceBench](https://github.com/Rajkumar-Ravichandran/TraceBench) / warehouse-agent portfolios—while commercial offerings optimize for trillion-scale object-storage graphs and hosted memory.

## Feature map (industry themes → ACG twist)

| Agent-context theme | ACG approach |
|---------------------|--------------|
| Graph primitives (decisions, traces, docs, …) | First-class `NodeKind` + validated JSON schema (`schema_version: 1`) |
| Traverse + search in one query | `acg traverse` + `acg search` (keyword + optional filters); explicit relevance composition |
| Temporal: what / when / why | `acg event` ledger rows on every mutable node update |
| Multi-tenant namespaces | `namespace` on all rows; SQLite file per project or shared DB |
| API + MCP for agents | `acg mcp` (stdio MCP tools) + JSON import/export |
| Object-storage durability | Optional **portable bundle** export (JSONL + manifest), S3-ready layout documented |
| Assisted modeling services | **Explicit schemas** + portfolio eval hooks—not proprietary crawlers |
| Public benchmark leaderboards | Honest **local smoke benchmarks** in `tests/`; integrate your own traces |

See [docs/COMPARISON.md](docs/COMPARISON.md), [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), [docs/PRIMITIVES.md](docs/PRIMITIVES.md), [docs/TRACE_BENCH.md](docs/TRACE_BENCH.md).

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
acg init --namespace demo ./acg-demo.db
acg ingest --db ./acg-demo.db --namespace demo examples/sketch/nodes.jsonl
acg traverse --db ./acg-demo.db --namespace demo --from decision:auth-middleware --depth 2
acg search --db ./acg-demo.db --namespace demo --query "auth"
pytest -q
```

## MCP (agents)

```bash
acg mcp --db ./acg-demo.db --namespace demo
```

Tools: `contextgraph_search`, `contextgraph_traverse`, `contextgraph_get_node`, `contextgraph_ingest_batch`. Details: [docs/MCP.md](docs/MCP.md).

## License

Apache-2.0. ACG is an independent design aimed at open agent-context ergonomics.

## Status

Early **0.1.x** — graph store, traverse, keyword search, temporal events, MCP, TraceBench-shaped export sketches. Not a drop-in replacement for hosted graph memory or OpenCypher/Bolt at scale.