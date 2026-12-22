#!/usr/bin/env bash
# Fast eval gates from docs/EVAL_SPINE.md (no pytest, no acg bench).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
export PATH="${ROOT}/.venv/bin:${PATH}"
python eval/check_published_metrics_files.py
python eval/check_baselines_tiers.py
python eval/check_published_recall_report.py
python eval/check_packaged_published_benchmarks.py
acg recall-report --check >/dev/null
python eval/check_manifest_fixtures_validate.py
python eval/check_manifest_policy_temporal.py
python eval/check_synthetic_scale_presets.py
python eval/check_forbidden_naming.py
python eval/check_discover_portfolio_golden.py
python eval/check_discover_portfolio_profiles.py
python eval/check_portfolio_upstream.py
echo "eval_spine_checks: ok"