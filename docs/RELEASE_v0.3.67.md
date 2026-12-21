# Release v0.3.67 — scale PRESETS eval gate

## Highlights

- **`eval/check_synthetic_scale_presets.py`** — bijection between scale-tier manifest synthetics (`hub-60`…`hub-160`) and `synthetic_bench.PRESETS`; verifies seed parity and checked-in JSONL matches generator output.
- Wired into **GitHub Actions `ci`**, [`ci_smoke.sh`](../scripts/ci_smoke.sh), and [`eval_spine_checks.sh`](../scripts/eval_spine_checks.sh).
- Documented in [PRIMITIVES.md](PRIMITIVES.md) and [EVAL_SPINE.md](EVAL_SPINE.md).

Portfolio task count unchanged (**75** tasks). Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.67`.