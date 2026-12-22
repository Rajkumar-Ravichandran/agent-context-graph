#!/usr/bin/env bash
# After pushing a v* tag, verify GitHub workflow conclusions (requires gh auth).
# Usage: ./scripts/gh_verify_tag_workflows.sh [vX.Y.Z] [--wait]
set -euo pipefail
if ! command -v gh >/dev/null 2>&1; then
  echo "gh_verify_tag_workflows: skip (gh not installed)" >&2
  exit 0
fi
WAIT=0
TAG=""
for arg in "$@"; do
  case "$arg" in
    --wait) WAIT=1 ;;
    v*) TAG="$arg" ;;
    *)
      echo "gh_verify_tag_workflows: unknown arg: $arg" >&2
      exit 2
      ;;
  esac
done
if [[ -z "$TAG" ]]; then
  TAG="$(git describe --tags --exact-match HEAD 2>/dev/null)" || true
fi
if [[ -z "$TAG" ]]; then
  echo "gh_verify_tag_workflows: pass a tag (vX.Y.Z) or check out a tagged commit" >&2
  exit 2
fi
SHA="$(git rev-parse "${TAG}^{commit}")"
echo "== GitHub workflows for $TAG ($SHA) =="
FAILED=0
REPO="${GH_REPO:-Rajkumar-Ravichandran/agent-context-graph}"
for wf in ci publish portfolio-upstream; do
  while true; do
    LINE="$(gh run list --repo "$REPO" --workflow="$wf" --limit 40 --json conclusion,headSha,status \
      -q ".[] | select(.headSha == \"$SHA\") | \"\\(.status)\\t\\(.conclusion // \"\")\"" | head -1)"
    if [[ -z "$LINE" ]]; then
      echo "  $wf: (no run for this commit yet)"
      if [[ "$WAIT" -eq 1 ]]; then
        sleep 20
        continue
      fi
      FAILED=1
      break
    fi
    STATUS="${LINE%%$'\t'*}"
    CONCLUSION="${LINE#*$'\t'}"
    if [[ "$STATUS" == "queued" || "$STATUS" == "in_progress" || "$STATUS" == "pending" ]]; then
      echo "  $wf: $STATUS"
      if [[ "$WAIT" -eq 1 ]]; then
        sleep 20
        continue
      fi
      FAILED=1
      break
    fi
    echo "  $wf: $CONCLUSION"
    if [[ "$CONCLUSION" != "success" ]]; then
      FAILED=1
    fi
    break
  done
done
if [[ "$FAILED" -ne 0 ]]; then
  exit 1
fi
echo "gh_verify_tag_workflows: ok"