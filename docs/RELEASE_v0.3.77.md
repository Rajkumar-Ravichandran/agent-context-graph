# Release v0.3.77 — bench hybrid HTTP + policy case coverage

## Highlights

- **`tests/test_http_bench_hybrid_context.py`** — `GET /v1/context?hybrid_embedding=true` on `model-governance-ladder` and `api-deprecation-ladder` matches `build_context` (hash hybrid on real bench JSONL).
- **`tests/test_bench_policy_cases_coverage.py`** — `bench_policy_cases` stays aligned with discover `start_id` and JSONL `valid_from`.

Portfolio unchanged (**81** tasks). Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.77`.