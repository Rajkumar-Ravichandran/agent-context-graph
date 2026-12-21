# Embeddings (explicit fusion)

Hybrid `acg context --hybrid-embedding` adds an `embedding` score term. Every stored vector records **`model`** (provider id) in `embedding_json`.

## Built-in providers

```bash
acg providers --json
```

| Provider | Use |
|----------|-----|
| `acg-hash-v1` | Default deterministic local vectors (no network). |
| `props-supplied-v1` | Pipelines write `props._acg_embedding.vector` + optional `model`; hash fallback if missing. |

Select at runtime:

```bash
export ACG_EMBEDDING_PROVIDER=acg-hash-v1   # default
```

## External model pipelines (BYO vectors)

ACG does not call third-party APIs in core. Compute embeddings offline, then ingest:

```json
{"record_type": "node", "id": "entity:x", "kind": "entity", "label": "X", "namespace": "demo",
 "props": {"_acg_embedding": {"vector": [0.01, 0.02, ...], "model": "your-model-v1"}}}
```

Set `ACG_EMBEDDING_PROVIDER=props-supplied-v1` before ingest/context. Fusion weights remain visible in API output (`weights.embedding`, per-node `scores.embedding`).

## Non-goals

Opaque hosted rerankers, blended scores without decomposition, or automatic API keys in the default CLI path.