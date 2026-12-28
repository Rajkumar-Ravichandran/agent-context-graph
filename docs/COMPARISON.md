# How ACG relates to commercial agent-context graphs

Large-scale **graph-shaped agent memory** products emphasize object-storage durability, hosted claimable databases, OpenCypher/Bolt clients, and assisted ontology modeling. ACG is a **complementary open project**, not a fork of any specific engine:

1. **License & operability** — Many distributed graph engines use source-available licenses. ACG is Apache-2.0 and runs as a single SQLite file for development and local checks.
2. **Determinism for DS/SWE** — ACG emphasizes reproducible ingest, event ledgers, and export shapes compatible with evaluation harnesses (TraceBench-style evidence), rather than opaque managed modeling services.
3. **Honest scale** — Cloud-native designs target massive document corpora and distributed recall. ACG documents **local limits** and portable bundles; scale-out is a later layer (S3 manifest replay), not a day-one marketing claim.
4. **Query model** — Combined traverse + semantic + resolve in one hosted query is powerful. ACG separates **structural traverse** from keyword search so agents (or your reranker) compose relevance explicitly—addressing “similar ≠ relevant” without pretending embeddings alone suffice.
5. **Hosted path** — Managed try-out flows are great for adoption. ACG has **no required cloud**; optional push to your own object storage.

## When to use which

| Managed / distributed graph memory | ACG |
|------------------------------------|-----|
| Production memory on a vendor cloud | Local/graph memory in your repo + local checks |
| OpenCypher + Bolt ecosystem | MCP + JSONL git-friendly artifacts |
| Large infra team | Portfolio eval + explainable temporal ledger |
| Vendor hackathons / ecosystem | Open-source positioning + custom primitives |

Primitive names (decisions, traces, docs, memories) reflect common agent-context vocabulary; storage and code here are independent.

Naming policy: forbidden vendor product strings are listed in [`data/policy/forbidden_terms.txt`](../data/policy/forbidden_terms.txt) and checked by `eval/check_forbidden_naming.py` in the local verification suite.
