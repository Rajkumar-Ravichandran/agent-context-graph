# Release v0.3.38 — temporal HTTP parity

## Highlights

- **`GET /v1/history`** — entity `events` + `node_revisions` + current node (same JSON as `acg history`).
- **`GET /v1/as-of`** — revision-backed node at `at_ts` (alias `ts`; same JSON as `acg as-of`).
- **Docs** — [QUERY.md](QUERY.md), [openapi.yaml](openapi.yaml), [PRIMITIVES.md](PRIMITIVES.md); `test_http_temporal.py`.

Portfolio task count unchanged (**33**).

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.38`.