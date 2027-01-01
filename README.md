# Agent Context Graph (ACG)

**Local-first knowledge graphs for AI agents** — decisions, traces, docs, relationships, memories, and knowledge with **temporal awareness**, exposed via CLI, HTTP, and MCP. Built for engineers who want production-grade *agent context* patterns without managed-cloud lock-in or opaque ontology models.

**ACG optimizes for deterministic, eval-gated context** you can run on a laptop, version in git, and wire into [TraceBench](https://github.com/Rajkumar-Ravichandran/TraceBench) / warehouse-agent portfolios.

## Feature map

| Theme | ACG v0.3+ |
|-------|----------|
| Graph primitives | `NodeKind` + `schemas/` validation |
| Traverse + search | FTS5 + **`acg context`** hybrid (explicit scores) |
| Memory context | Optional exact deduplication of repeated, isolated memory nodes; graph-linked nodes remain intact |
| Evidence reflection | Deterministic support/contradiction audit for memory and knowledge nodes; no model call or truth score |
| Temporal | Node and edge revisions, validity windows, `history`, **`as-of`**, event diffs |
| Namespaces | All rows isolated by `namespace` |
| Source code | Read-only Python AST graph, optional JavaScript/TypeScript import graph, and explicit Python source-flow audit |
| Test impact | Prioritized Python and web test candidates with graph and path evidence; full-suite recommendation remains visible |
| Agents | MCP (8 tools), read-only **HTTP** on `:8791` |
| Durability | Bundle v2 export/import, Docker demo |
| Portfolio | **156-task** `export-discover --portfolio` (52 profiles: 1:1 bench manifest incl. scale hub-60/80/100/120/140/160/180/200/220/240/260/280/300/320/340/360/380/400/420); TraceBench `acg-discover-import` ([#150](https://github.com/Rajkumar-Ravichandran/TraceBench/pull/150)); upstream checklist [PORTFOLIO_UPSTREAM.md](docs/PORTFOLIO_UPSTREAM.md) |

**Roadmap:** [docs/ROADMAP.md](docs/ROADMAP.md) · **Eval spine:** [docs/EVAL_SPINE.md](docs/EVAL_SPINE.md) · **Local checks:** [docs/CI.md](docs/CI.md) · **Queries:** [docs/QUERY.md](docs/QUERY.md)

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
# or from a release tag: see docs/PUBLISHING.md
acg init ./acg-demo.db
acg ingest --db ./acg-demo.db --namespace demo --strict-edges examples/sketch/nodes.jsonl
acg context --db ./acg-demo.db --namespace demo --task "payments auth" --depth 2
acg traverse --db ./acg-demo.db --namespace demo --from function:auth-middleware --depth 2
# Optional source graph. Review and validate the output before ingest.
acg scan-python --repo . --namespace source --out /tmp/acg-source.jsonl
# Optional JavaScript/TypeScript graph; install with pip install -e ".[source-js]".
acg scan-js --repo . --namespace source --out /tmp/acg-source-js.jsonl
acg test-impact --repo . --base origin/main
acg validate --namespace source --strict-edges /tmp/acg-source.jsonl
acg ingest --db ./acg-demo.db --namespace source --strict-edges /tmp/acg-source.jsonl
# Optional configured source-to-sink security review. It writes a separate report.
acg audit-python-flows --repo . --rules examples/source-flow/rules.json --out /tmp/acg-source-flows.json
pytest -q
```

`scan-python` reads tracked Python files from the Git worktree. It does not import or run source.
It writes deterministic module, class, and function nodes, plus local import, definition, and
conservatively resolved call edges. Each edge marks explicit declarations/imports as `EXTRACTED`
and statically resolved call targets as `INFERRED`; this is provenance, not a runtime guarantee.
It records file paths, line ranges, SHA-256 hashes, the Git
`HEAD`, and whether tracked Python files are dirty. It omits source text. The output stays separate
from the database until you run `ingest`. See [docs/SOURCE_SCAN.md](docs/SOURCE_SCAN.md) for the
supported resolution rules, limits, and known gaps.

`test-impact` uses these graphs to list test files that call or import changed Python and web code. It also
checks test filenames and reports changes that need a full-suite review. The report is a test
priority list. It does not prove that omitted tests are safe to skip. See
[`docs/TEST_IMPACT.md`](docs/TEST_IMPACT.md).

`scan-js` reads tracked JavaScript, JSX, TypeScript, and TSX files with an optional Tree-sitter
extra. It records module nodes and literal ES import or re-export links, including supported local
`tsconfig` path aliases. It ignores known non-source assets and does not execute source or resolve
package exports, dynamic imports, or CommonJS calls. `test-impact` uses these links when the
optional parser is installed. A parser or config error marks the scan incomplete; `test-impact`
reports the reason and recommends the full suite. See
[`docs/SOURCE_SCAN_JS.md`](docs/SOURCE_SCAN_JS.md).

`audit-python-flows` checks configured source and sink calls with conservative local data-flow
rules. It does not prove exploitability or safety. See [docs/SOURCE_FLOW_AUDIT.md](docs/SOURCE_FLOW_AUDIT.md)
for the rule format, evidence, and analysis limits.

Edges can include `valid_from` and `valid_to`. When an edge with the same ID changes, ACG stores its
previous endpoints, relationship type, properties, and validity window. Use `acg traverse --at-ts`
or `acg context --at-ts` to query the historical graph. Portable bundle v3 preserves edge history.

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
acg bench-context-budget --budgets 512,1024,2048,4096
acg bench-temporal-memory
```

Published recalls for default and optional scale/props tiers are in
[`data/benchmarks/published_metrics.json`](data/benchmarks/published_metrics.json) and
[`published_metrics_props.json`](data/benchmarks/published_metrics_props.json). Local checks pin
FTS and hybrid benchmark results. See [`docs/BENCH.md`](docs/BENCH.md) and
[`docs/EMBEDDINGS.md`](docs/EMBEDDINGS.md).
Fast local FTS-only: `acg bench --fts-only`.

`bench-context-budget` measures gold-evidence recall and serialized bytes across local context
limits. It makes no model calls. It does not measure answer quality.
`bench-temporal-memory` checks historical versions and retrieval stability after synthetic stale
memories are added. It also measures optional exact-duplicate filtering: the synthetic distractor
slot rate falls from 80% to 20%, with one distinct distractor still present. See
[`docs/TEMPORAL_MEMORY_BENCH.md`](docs/TEMPORAL_MEMORY_BENCH.md).

## Status

**v0.3.122** — [CHANGELOG](CHANGELOG.md) · [EVAL_SPINE](docs/EVAL_SPINE.md) · [ROADMAP](docs/ROADMAP.md) · [PLAN](docs/PLAN.md). Release: [RELEASE_v0.3.122.md](docs/RELEASE_v0.3.122.md) · [`RECALL_REPORT.md`](data/benchmarks/RECALL_REPORT.md).
