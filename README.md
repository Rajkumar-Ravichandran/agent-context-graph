# Agent Context Graph (ACG)

**Local-first knowledge graphs for AI agents** — decisions, traces, docs, relationships, memories, and knowledge with **temporal awareness**, exposed via CLI, HTTP, and MCP. Built for engineers who want production-grade *agent context* patterns without managed-cloud lock-in or opaque ontology models.

**ACG optimizes for deterministic, eval-gated context** you can run on a laptop, version in git, and wire into [TraceBench](https://github.com/Rajkumar-Ravichandran/TraceBench) / warehouse-agent portfolios.

## Feature map

| Theme | ACG v0.3+ |
|-------|----------|
| Graph primitives | `NodeKind` + `schemas/` validation |
| Traverse + search | FTS5 + **`acg context`** hybrid (explicit scores) |
| Temporal | Revisions, `history`, **`as-of`**, event diffs |
| Namespaces | All rows isolated by `namespace` |
| Agents | MCP (7 tools), read-only **HTTP** on `:8791` |
| Durability | Bundle v2 export/import, Docker demo |
| Portfolio | `acg-discover-import` ([#150](https://github.com/Rajkumar-Ravichandran/TraceBench/pull/150)); [fixture](fixtures/tracebench/), [`acg bench`](docs/BENCH.md), [`export-discover`](docs/TRACE_BENCH.md) |

**Roadmap:** [docs/ROADMAP.md](docs/ROADMAP.md) · **Queries:** [docs/QUERY.md](docs/QUERY.md) · **Ops:** [docs/OPERATIONS.md](docs/OPERATIONS.md)

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
acg init ./acg-demo.db
acg ingest --db ./acg-demo.db --namespace demo --strict-edges examples/sketch/nodes.jsonl
acg context --db ./acg-demo.db --namespace demo --task "payments auth" --depth 2
acg traverse --db ./acg-demo.db --namespace demo --from function:auth-middleware --depth 2
pytest -q
```

## MCP

```bash
acg mcp --db ./acg-demo.db --namespace demo
```

See [docs/MCP.md](docs/MCP.md).

## License

Apache-2.0.

## Benchmarks (local, reproducible)

```bash
acg bench   # sketch graph recall@gold — see docs/BENCH.md
```

On the auth-middleware sketch (2026-12-21): **recall@gold = 1.0** (3/3) for FTS+graph and for optional hybrid embedding (`--hybrid-embedding`). Provider registry: [`docs/EMBEDDINGS.md`](docs/EMBEDDINGS.md), `acg providers`.

## Status

**0.3.x** — [ROADMAP](docs/ROADMAP.md) phases **A–I** shipped (bench manifest, TraceBench discover import, hybrid context, provider registry). Next: larger benchmark suites and optional hosted sync—see ROADMAP Phase J ideas in docs.