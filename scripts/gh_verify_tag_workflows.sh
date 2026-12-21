#!/usr/bin/env bash
# After pushing a v* tag, verify GitHub workflow conclusions (requires gh auth).
set -euo pipefail
if ! command -v gh >/dev/null 2>&1; then
  echo "gh_verify_tag_workflows: skip (gh not installed)" >&2
  exit 0
fi
TAG=""
TAG="$(git describe --tags --exact-match HEAD 2>/dev/null)" || true
if [[ -z "$TAG" ]]; then
  echo "gh_verify_tag_workflows: skip (HEAD is not an exact tag)" >&2
  exit 0
fi
SHA="$(git rev-parse HEAD)"
echo "== GitHub workflows for $TAG ($SHA) =="
FAILED=0
for wf in ci publish portfolio-upstream; do
  CONCLUSION="$(gh run list --workflow="$wf" --limit 30 --json conclusion,headSha \
    -q ".[] | select(.headSha == \"$SHA\") | .conclusion" | head -1)"
  if [[ -z "$CONCLUSION" ]]; then
    echo "  $wf: (no run for this commit yet)"
    FAILED=1
    continue
  fi
  echo "  $wf: $CONCLUSION"
  if [[ "$CONCLUSION" != "success" ]]; then
    FAILED=1
  fi
done
if [[ "$FAILED" -ne 0 ]]; then
  exit 1
fi
echo "gh_verify_tag_workflows: ok"