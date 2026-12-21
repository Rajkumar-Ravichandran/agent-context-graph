# Release v0.3.42 — manifest fixture validation gate

## Highlights

- **`eval/check_manifest_fixtures_validate.py`** — every manifest bench JSONL (12 fixtures, incl. scale + props) must pass `validate --strict-edges`.
- Wired into **GitHub Actions**, [`ci_smoke.sh`](../scripts/ci_smoke.sh), and [`eval_spine_checks.sh`](../scripts/eval_spine_checks.sh).
- **[EVAL_SPINE.md](EVAL_SPINE.md)** + **PRIMITIVES.md** document the gate; `tests/test_manifest_fixtures_validate.py`.

Portfolio unchanged (**36** tasks).

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.42`.