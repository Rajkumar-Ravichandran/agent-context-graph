# Release v0.3.107 — Phase F+ Q3 completion (all policy ladders in factory)

## Highlights

- **Q3** — `parse_policy_ladder_rows` loads every default-tier template `*-ladder` from manifest JSONL (24 presets); CI `check_policy_ladder_presets.py` reports `unregistered_policy_ladders: 0`.
- Preserves ladder shape variants (audit trace props, `CALLS` to portal vs primary) when round-tripping through `generate_rows`.

No fixture cardinality or discover task count change (release discipline caps unchanged).

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.107`.