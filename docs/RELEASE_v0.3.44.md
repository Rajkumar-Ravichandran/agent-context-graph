# Release v0.3.44 — discover need_graph node refs

## Highlights

- **`check_discover_portfolio_profiles.py`** — each profile’s `need_graph.start_id` and `required_evidence` ids must exist as nodes in that fixture’s JSONL.
- **`acg.bench.node_ids_in_fixture_jsonl`** shared with manifest validation; `tests/test_discover_need_graph_refs.py`.

Portfolio task count unchanged (**36**).

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.44`.