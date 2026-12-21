# Release v0.3.40 — bundle temporal restore

## Highlights

- **`import-bundle`** now restores **`events.jsonl`** and **`revisions.jsonl`** from portable bundles (snapshot restore — no synthetic ingest events).
- **`GraphStore.restore_*_snapshot`** helpers preserve timestamps and existing embeddings on DR import.
- **`test_bundle_preserves_temporal_ledger`** — `as-of` / revision counts survive export → import.

Portfolio task count unchanged (**36**).

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.40`.