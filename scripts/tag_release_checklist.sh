#!/usr/bin/env bash
# Run on a tagged release commit after pushing the tag (see docs/HUB_SYNC.md).
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
echo "== ACG tag release checklist =="
echo "Version: $(grep -E '^version' pyproject.toml | head -1)"
./scripts/ci_smoke.sh
echo ""
echo "Next (manual):"
echo "  - GitHub Actions: ci + publish + portfolio-upstream on the v* tag"
echo "  - gh release create (if not already)"
echo "  - Local github-portfolio/: docs/HUB_SYNC.md"
echo "tag_release_checklist: ok"