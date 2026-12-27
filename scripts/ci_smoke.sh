#!/usr/bin/env bash
# Run the local verification smoke suite. No hosted workflow is used.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
export PATH="${ROOT}/.venv/bin:${PATH}"
python -m pytest -q
python eval/check_published_metrics_files.py
python eval/check_baselines_tiers.py
python eval/publish_recall_report.py --format json >/dev/null
python eval/check_published_recall_report.py
python eval/check_packaged_published_benchmarks.py
acg recall-report --check >/dev/null
python eval/check_forbidden_naming.py
acg validate --namespace demo examples/sketch/nodes.jsonl --strict-edges
python eval/check_manifest_fixtures_validate.py
python eval/check_manifest_policy_temporal.py
python eval/check_synthetic_scale_presets.py
python eval/check_policy_ladder_presets.py
python eval/check_release_policy.py
acg bench >/tmp/acg-bench-smoke.json
python eval/check_bench_report.py /tmp/acg-bench-smoke.json
acg bench --include-props-embedding >/tmp/acg-bench-props-smoke.json
python eval/check_bench_report.py /tmp/acg-bench-props-smoke.json --include-props-embedding
acg init /tmp/acg-smoke.db
acg ingest --db /tmp/acg-smoke.db --namespace demo --strict-edges examples/sketch/nodes.jsonl
acg export-discover --db /tmp/acg-smoke.db --out /tmp/acg-discover-smoke.json
python eval/validate_discover_summary.py /tmp/acg-discover-smoke.json
acg export-discover --portfolio --db /tmp/acg-portfolio-smoke.db --out /tmp/acg-portfolio-smoke.json
python eval/validate_discover_summary.py /tmp/acg-portfolio-smoke.json
python eval/check_discover_portfolio_golden.py
python eval/check_discover_portfolio_profiles.py
python eval/check_portfolio_upstream.py
echo "ci_smoke: ok"
