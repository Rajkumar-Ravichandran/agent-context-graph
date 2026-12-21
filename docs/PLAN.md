# Execution plan (v0.1 → v0.3)

## Problem

Agents need **connected context** (who owns X, what breaks if Y changes, what we decided last quarter). Vector search alone returns similar text, not **relevant structure**. The category of unified graph + memory primitives is maturing; distributed engines target S3-scale Rust infrastructure.

## Positioning (original design)

| Layer | Typical commercial stack | ACG v0.1 |
|-------|--------------------------|----------|
| Storage engine | Object-store LSM, GraphBLAS | SQLite WAL, in-process |
| Query language | OpenCypher subset + Bolt | JSON API + CLI + MCP tools |
| Cloud | Claimable DB, usage billing | None required |
| Modeling | Assisted ontology services | User-supplied JSONL + `NodeKind` |
| License | Often source-available | Apache-2.0 |
| Portfolio fit | General | TraceBench evidence + need-graph export hooks |

## v0.1 (this repo) — shipped scope

- [x] Namespace-isolated node/edge store (SQLite)
- [x] Primitives: Decision, Trace, Doc, Relationship, Memory, Knowledge (+ generic Entity)
- [x] Temporal event ledger (what / when / why)
- [x] Traverse (BFS, rel-type filters, max depth)
- [x] Keyword search (label + serialized props)
- [x] JSONL ingest + portable bundle export
- [x] MCP stdio server (four tools)
- [x] Pytest + sketch example (auth middleware dependency walkthrough)
- [x] Comparison + architecture docs
- [x] TraceBench need-graph export (`acg export-tracebench`)
- [x] GitHub CI workflow

## v0.2 (next)

- FTS5 index; optional embedding column with **explicit** fusion scores in API
- Read-only Bolt/HTTP adapter *or* OpenCypher subset translator (evaluate scope)
- `acg export-tracebench` → need-graph JSON for context-benchmark fixtures
- Docker compose + volume backup

## v0.3 (visibility / benchmark story)

- Published recall micro-bench on sketch graphs (deterministic gold paths)
- Integration examples: Cursor agent rules, KGA skill memory sidecar
- Optional managed sync (user's S3 bucket only—no ACG cloud)

## Non-goals (v0.1)

- Reimplementing distributed graph-node / indexer / object-store LSM stacks
- Competing on public long-context benchmarks without a reproducible local harness
- Fully automatic ontology induction without human-readable schemas