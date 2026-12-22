#!/usr/bin/env bash
# Phase F+ Q1–Q4 fast acceptance (no full pytest; see docs/ROADMAP.md).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
export PATH="${ROOT}/.venv/bin:${PATH}"
python -m pytest -q \
  tests/test_need_graph_check.py \
  tests/test_http_need_graph_check.py \
  tests/test_publish_recall_report.py \
  tests/test_cli_recall_report.py \
  tests/test_http_recall_check.py \
  tests/test_mcp_recall_check.py \
  tests/test_policy_ladder_presets.py
acg recall-report --check >/dev/null
python eval/check_published_recall_report.py
python eval/check_packaged_published_benchmarks.py
python eval/check_policy_ladder_presets.py
python eval/check_release_policy.py
echo "phase_f_plus_acceptance: ok"