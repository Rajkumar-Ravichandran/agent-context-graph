# Release v0.3.69 — HTTP as-of on bench policy

## Highlights

- **`tests/test_http_bench_policy_as_of.py`** — `GET /v1/as-of` on ingested `model-governance-ladder` matches `as_of_payload` before and at `valid_from` (extends sketch-only HTTP temporal parity to real bench JSONL).
- **`tag_release_checklist.sh`** — reminds to append `print_hub_trend_row.py` for hub `TREND_LEDGER.jsonl`.

Portfolio unchanged (**75** tasks). Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.69`.