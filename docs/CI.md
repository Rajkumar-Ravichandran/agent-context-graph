# Continuous integration

Gate map: [EVAL_SPINE.md](EVAL_SPINE.md). Workflow: [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) on `main`, pull requests, and version tags `v*`.

## Gates (in order)

| Step | Purpose |
|------|---------|
| `pytest -q` | Unit/integration tests (197+), bench manifests, discover golden, naming policy |
| `python eval/check_published_metrics_files.py` | All three `published_metrics*.json` parse + required keys |
| `python eval/check_published_recall_report.py` | Pinned `RECALL_REPORT.md` + per-fixture baseline floors across tiers |
| `acg recall-report --check` | CLI recall gate (same floors; mirrored in `ci_smoke` / GitHub `ci`) |
| `python eval/check_baselines_tiers.py` | `baselines*.json` bijection with manifest tiers |
| `python eval/check_forbidden_naming.py` | No forbidden vendor product strings in tracked text |
| `acg validate … --strict-edges` | Sketch JSONL schema + edge rules |
| `eval/check_manifest_fixtures_validate.py` | All manifest bench JSONL strict validation |
| `eval/check_manifest_policy_temporal.py` | Decision-policy `valid_from` + as-of ingest gate |
| `eval/check_synthetic_scale_presets.py` | Scale synthetic manifest ↔ `hub-*` PRESETS bijection |
| `eval/check_policy_ladder_presets.py` | Policy ladder presets ↔ JSONL parity (Phase F+ Q3) |
| `eval/check_release_policy.py` | Default/scale fixture caps unless `ALLOW_*_BUMP` (Phase F+ Q4) |
| `acg bench` | Default-tier recall gates; artifact `bench-ci-report.json` uploaded |
| `eval/check_bench_report.py` | Bench JSON FTS + `all_fixtures_hybrid_embedding` vs `published_metrics.json` |
| Job `bench-scale` (main/tags) | `acg bench --include-scale` vs `published_metrics_scale.json` |
| Job `bench-props` (main/tags) | `acg bench --include-props-embedding` vs `published_metrics_props.json` |
| `eval/diff_bench_reports.py` | Manual: diff two downloaded `acg-bench-report` artifacts between releases |
| `export-discover` + `validate_discover_summary.py` | Sketch portable summary |
| `export-discover --portfolio` + validators | 156-task portfolio summary |
| `python eval/check_discover_portfolio_golden.py` | Checked-in golden matches live generator |
| `python eval/check_discover_portfolio_profiles.py` | Golden task names / counts ↔ `discover_profiles.json` |
| `python eval/check_portfolio_upstream.py` | Optional TraceBench sibling `total_tasks` parity (local / full workspace) |

## Local parity

```bash
pip install -e ".[dev]"
`./scripts/ci_smoke.sh` (published_metrics sanity + default + props bench gates)
./scripts/tag_release_checklist.sh   # after cutting a v* tag
```

Scale-tier benches (optional): `ACG_BENCH_INCLUDE_SCALE=1 pytest tests/test_scale_fixtures.py -q`

## Status

| Workflow | Trigger | Purpose |
|----------|---------|---------|
| `ci` | `main`, PRs, `v*` tags | Tests, bench parity, discover gates |
| `publish` | `v*` tags (+ manual upload) | `build` + `twine check` on every tag; PyPI upload only on `workflow_dispatch` |
| `portfolio-upstream` | `v*` tags, `workflow_dispatch` | Clone TraceBench + KGA; `--require-tracebench --require-kga` |

Latest `main` should be green before tagging; on **`v*` tags** expect **ci**, **publish**, and **portfolio-upstream** — see [`RELEASE_v0.3.16.md`](RELEASE_v0.3.16.md).