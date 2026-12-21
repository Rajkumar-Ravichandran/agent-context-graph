# Release v0.3.20 — eval spine hardening

December 2026 · Apache-2.0

## Highlights

- **`ci_smoke.sh`** — props bench gate (parity with `bench-props` CI job).
- **`diff_bench_reports.py`** — hybrid recall drift detection fixed (`hybrid:<fixture>` keys).
- **`check_published_metrics_files.py`** — sanity check for all three published bench snapshots; runs in **CI**, `eval_spine_checks.sh`, and pytest.

No change to default seven-fixture recalls or **21-task** discover scope.

## Verify

```bash
./scripts/ci_smoke.sh
./scripts/eval_spine_checks.sh
```

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.20`.