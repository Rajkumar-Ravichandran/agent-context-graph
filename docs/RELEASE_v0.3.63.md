# Release v0.3.63 — policy temporal gate expansion

## Highlights

- **`eval/check_manifest_policy_temporal.py`** — extends the v0.3.62 ladder gate to **all 19** discover profiles whose `need_graph.start_id` is a `decision:` node (`release-train`, `decision-chain`, `service-mesh`, scale hubs, etc.).
- **`check_manifest_ladder_temporal.py`** remains as a thin backward-compatible wrapper.
- Docs: [PRIMITIVES.md](PRIMITIVES.md), [EVAL_SPINE.md](EVAL_SPINE.md), [CI.md](CI.md).

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.63`.