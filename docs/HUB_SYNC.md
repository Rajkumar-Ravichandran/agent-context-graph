# Portfolio hub sync (local `github-portfolio/`)

ACG is the eval-spine companion to the top-six repos. Hub files live in the portfolio workspace; they are **not** vendored into this git repository.

## When to sync

Run this checklist after **`main` is green**, you have cut a **`v*`** tag, and (optionally) published a [GitHub Release](https://github.com/Rajkumar-Ravichandran/agent-context-graph/releases).

| Step | Action |
|------|--------|
| 1 | `./scripts/tag_release_checklist.sh` on the tag commit (includes `ci_smoke.sh`) |
| 2 | `./scripts/gh_verify_tag_workflows.sh vX.Y.Z` (optional `--wait`) — **`ci`**, **`publish`**, **`portfolio-upstream`** on the tag commit |
| 3 | If discover profiles changed: [PORTFOLIO_UPSTREAM.md](PORTFOLIO_UPSTREAM.md) + **`portfolio-upstream`** workflow (runs automatically on `v*` tags when enabled in CI) |
| 4 | Update hub files below (or run **`sync_hub_companion_version.py`** + **`print_hub_trend_row.py`**) |
| 5 | `docs/ROADMAP.md` execution log if the milestone warrants a new phase note |

Skip hub edits for doc-only patches that do not change eval gates, version story, or portfolio task count.

## Hub file edits

1. **Version bump (companion lines):**

```bash
export HUB_ROOT=/path/to/github-portfolio   # or --hub-root
./scripts/hub_release_sync.sh "short twist: what shipped in this tag"
```

`hub_release_sync.sh` runs **`sync_hub_companion_version.py`** and appends **`print_hub_trend_row.py`** to `TREND_LEDGER.jsonl`. Version-only bump without a new trend line:

```bash
python scripts/sync_hub_companion_version.py --hub-root "$HUB_ROOT"
```

Updates **`PORTFOLIO_INDEX.md`** and **`EVAL_STACK.md`** agent-context-graph `**vX.Y.Z**` from `pyproject.toml`.

2. **`github-portfolio/PORTFOLIO_INDEX.md`** — companion blurb: discover task count, recall gates (manual prose if the release story changed).
3. **`github-portfolio/EVAL_STACK.md`** — ACG table row gate bullets aligned with [CI.md](CI.md) when gates changed.
4. **`github-portfolio/TREND_LEDGER.jsonl`** — append one JSONL line:

```bash
python scripts/print_hub_trend_row.py \
  "short twist: what shipped in this tag" \
  >> /path/to/github-portfolio/TREND_LEDGER.jsonl
```

`print_hub_trend_row.py` reads `version` from `pyproject.toml` and sets `artifact` to the matching GitHub **release tag** URL.

## Copy-paste gate phrases (2026-12 baseline)

Use or adapt when bumping the hub blurb:

- **Discover:** `156-task` `export-discover --portfolio`
- **Bench:** FTS + hybrid embedding JSON ↔ `published_metrics` (`check_bench_report.py`); pinned [`RECALL_REPORT.md`](../data/benchmarks/RECALL_REPORT.md); `acg recall-report --check`; `bench-scale` + `bench-props` jobs on main/tags
- **Upstream:** TraceBench summary + KGA builder parity (`portfolio-upstream` workflow)
- **Distribution:** wheel includes `discover_profiles.json` + `published_benchmarks/*`; tag **`publish`** runs `acg recall-report --check` on installed wheel

## Related docs

- [PORTFOLIO_UPSTREAM.md](PORTFOLIO_UPSTREAM.md) — TraceBench/KGA task-count parity
- [RELEASE_v0.3.15.md](RELEASE_v0.3.15.md) / [CHANGELOG.md](../CHANGELOG.md) — release narrative for hub twist text