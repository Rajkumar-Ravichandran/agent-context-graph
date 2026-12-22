# Release v0.3.110 — CI parity (Phase F+ gates on GitHub)

## Highlights

- **`.github/workflows/ci.yml`** — `test` job now runs `check_policy_ladder_presets.py` and `check_release_policy.py`, matching [`scripts/ci_smoke.sh`](../scripts/ci_smoke.sh).
- **`tests/test_ci_smoke_parity.py`** — fails if those gates drift out of sync between local smoke and GitHub CI.

No bench fixture or portfolio task count change.

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.110`.