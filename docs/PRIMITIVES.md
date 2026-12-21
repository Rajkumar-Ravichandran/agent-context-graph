# Primitives

| Kind | Use |
|------|-----|
| `decision` | Ship/hold choices with validity window |
| `trace` | Agent run segments, tool calls |
| `doc` | Documents or specs |
| `relationship` | Explicit link entities |
| `memory` | Agent-learned preferences |
| `knowledge` | Team ownership, policies |
| `entity` | Code, services, functions |

Temporal ledger: every upsert appends an `events` row (`what_changed`, `when_ts`, `why_text`).

JSONL ingest: set `record_type` to `node` or `edge`. All rows share one `namespace`.