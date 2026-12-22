#!/usr/bin/env bash
# Bump local github-portfolio companion version + append trend row (see docs/HUB_SYNC.md).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
if [[ -z "${HUB_ROOT:-}" ]]; then
  echo "hub_release_sync: set HUB_ROOT to your github-portfolio/ directory" >&2
  exit 2
fi
TWIST="${1:-}"
if [[ -z "$TWIST" ]]; then
  echo "hub_release_sync: pass twist text for TREND_LEDGER.jsonl" >&2
  exit 2
fi
python scripts/sync_hub_companion_version.py --hub-root "$HUB_ROOT"
python scripts/print_hub_trend_row.py "$TWIST" >> "${HUB_ROOT}/TREND_LEDGER.jsonl"
echo "hub_release_sync: ok (companion version + trend row)"