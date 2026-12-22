#!/usr/bin/env bash
# Run on a tagged release commit after pushing the tag (see docs/HUB_SYNC.md).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
echo "== ACG tag release checklist =="
echo "Version: $(grep -E '^version' pyproject.toml | head -1)"
echo "Pinned recall: acg recall-report --check  # expect recall_ok true"
echo "Q4 eval expansion: default cap + scale cap in data/benchmarks/release_policy.json"
echo "  If you raised fixture cardinality: ALLOW_DEFAULT_FIXTURE_BUMP=1 ALLOW_SCALE_BUMP=1 ./scripts/ci_smoke.sh"
./scripts/phase_f_plus_acceptance.sh
./scripts/ci_smoke.sh
if git describe --tags --exact-match HEAD &>/dev/null; then
  ./scripts/gh_verify_tag_workflows.sh || true
fi
echo ""
echo "Next (manual):"
echo "  - Re-run ./scripts/gh_verify_tag_workflows.sh after Actions finish (ci + publish + portfolio-upstream)"
echo "  - gh release create (if not already)"
echo "  - Local github-portfolio/: docs/HUB_SYNC.md"
echo "  - HUB_ROOT=/path/to/github-portfolio python scripts/sync_hub_companion_version.py"
echo "  - Trend row: python scripts/print_hub_trend_row.py \"release twist\" >> \"\$HUB_ROOT/TREND_LEDGER.jsonl\""
echo "tag_release_checklist: ok"