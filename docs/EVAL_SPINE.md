# Eval spine (ACG in the portfolio)

One-page map of **eval-gated** artifacts and gates. Apache-2.0 · local-first · no forbidden vendor naming in tracked sources.

## Bench recall

| Artifact | Gate |
|----------|------|
| [`data/benchmarks/published_metrics.json`](../data/benchmarks/published_metrics.json) | FTS + `fixtures_hybrid_embedding` recalls |
| [`published_metrics_scale.json`](../data/benchmarks/published_metrics_scale.json) | Scale-tier optional snapshot |
| [`published_metrics_props.json`](../data/benchmarks/published_metrics_props.json) | `props_embedding` tier (`bench-props` job) |
| `acg bench` → [`eval/check_bench_report.py`](../eval/check_bench_report.py) | CI + `ci_smoke.sh` |
| [`eval/refresh_published_metrics.py`](../eval/refresh_published_metrics.py) | Maintainer refresh; validates metrics JSON + rewrites `RECALL_REPORT.md` |
| [`eval/check_published_metrics_files.py`](../eval/check_published_metrics_files.py) | CI + `eval_spine_checks.sh` — hybrid parity; manifest ids/tasks/gold; scale + props tier metadata |
| [`eval/diff_bench_reports.py`](../eval/diff_bench_reports.py) | Compare bench JSON across releases |
| [`eval/check_manifest_fixtures_validate.py`](../eval/check_manifest_fixtures_validate.py) | All **39** manifest JSONL: `validate --strict-edges` + **`gold_ids` present as nodes** (CI + `ci_smoke`) |
| [`eval/check_manifest_policy_temporal.py`](../eval/check_manifest_policy_temporal.py) | Decision-policy fixtures: `valid_from` + as-of before/at ingest gate (CI + `ci_smoke`) |
| [`eval/check_synthetic_scale_presets.py`](../eval/check_synthetic_scale_presets.py) | Scale synthetics ↔ `hub-60`…`hub-420` PRESETS + default `synthetic-hub-40` ↔ `hub-40` (CI + `ci_smoke`) |
| [`eval/check_baselines_tiers.py`](../eval/check_baselines_tiers.py) | All `baselines*.json` **1:1** with manifest tiers (`eval_spine_checks.sh` + pytest) |
| [`baselines.json`](../data/benchmarks/baselines.json) | Default-tier recall floors; **1:1** with manifest default fixtures (`tests/test_baselines_manifest.py`, `tests/test_bench_baselines.py`) |
| [`baselines_scale.json`](../data/benchmarks/baselines_scale.json) | Scale-tier recall floors; **1:1** with `tier: scale` fixtures (`tests/test_baselines_scale_manifest.py`, `tests/test_bench_baselines_scale.py`) |
| [`baselines_props.json`](../data/benchmarks/baselines_props.json) | Props-tier recall floors; **1:1** with `tier: props_embedding` fixtures (`tests/test_baselines_props_manifest.py`, `tests/test_bench_baselines_props.py`) |
| Hybrid recall floors | Same `baselines*.json` floors applied to `run_all_fixtures_embedding_bench` per tier (`tests/test_bench_baselines_hybrid.py`) |

| [`scripts/phase_f_plus_acceptance.sh`](../scripts/phase_f_plus_acceptance.sh) | ROADMAP Q1–Q4 fast slice (need-graph + recall + ladder factory + release caps) |

Docs: [BENCH.md](BENCH.md) · [EMBEDDINGS.md](EMBEDDINGS.md)

## Discover portfolio

| Artifact | Gate |
|----------|------|
| [`examples/discover/summary-portfolio.json`](../examples/discover/summary-portfolio.json) | Golden **156** tasks (52 profiles; 1:1 manifest) |
| [`data/benchmarks/RECALL_REPORT.md`](../data/benchmarks/RECALL_REPORT.md) | Pinned multi-tier recall narrative (default + scale + props hybrid) |
| `acg recall-report` / [`eval/publish_recall_report.py`](../eval/publish_recall_report.py) | Regenerate recall markdown/json (`acg.recall_report`) |
| [`eval/check_published_recall_report.py`](../eval/check_published_recall_report.py) | CI + `ci_smoke` — baseline floors + stale `RECALL_REPORT.md` |
| [`eval/check_packaged_published_benchmarks.py`](../eval/check_packaged_published_benchmarks.py) | Wheel `published_benchmarks/*` ↔ `data/benchmarks` |
| [`eval/check_policy_ladder_presets.py`](../eval/check_policy_ladder_presets.py) | Policy ladder PRESETS ↔ JSONL parity (Q3) |
| [`eval/check_release_policy.py`](../eval/check_release_policy.py) | Default/scale fixture caps unless opt-in env (Q4) |
| `acg export-discover` / `--portfolio` | discover validators; profiles checker = **1:1** manifest ↔ profiles + `published_metrics` tiers + need_graph refs ⊆ fixture JSONL + golden `fixture_need_graphs` ↔ profile `need_graph` |
| TraceBench + KGA siblings | [`check_portfolio_upstream.py`](../eval/check_portfolio_upstream.py) — TraceBench file must **byte-match** ACG golden · **`portfolio-upstream`** workflow |

Docs: [TRACE_BENCH.md](TRACE_BENCH.md) · [PORTFOLIO_UPSTREAM.md](PORTFOLIO_UPSTREAM.md)

## Policy & primitives

| Gate | Doc |
|------|-----|
| Forbidden vendor strings | [`eval/check_forbidden_naming.py`](../eval/check_forbidden_naming.py) |
| Review-grade graph behavior | [PRIMITIVES.md](PRIMITIVES.md) |

## Release ops

```bash
./scripts/ci_smoke.sh                 # full local CI parity (pytest + default + props bench)
./scripts/eval_spine_checks.sh          # discover + naming only (fast)
./scripts/tag_release_checklist.sh      # on tag commit
./scripts/gh_verify_tag_workflows.sh    # after GitHub Actions finish
```

[CI.md](CI.md) · [HUB_SYNC.md](HUB_SYNC.md) · [ROADMAP.md](ROADMAP.md)