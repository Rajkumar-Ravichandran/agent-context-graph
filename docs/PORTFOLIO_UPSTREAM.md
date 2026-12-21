# Portfolio upstream parity

When **`data/discover/profiles.json`** changes (add/remove profiles or tasks), keep these artifacts aligned on **`total_tasks`** (currently **30** from ten profiles × three tasks each: seven default benches + `auth-middleware-props-supplied` + scale `synthetic-hub-60` + `synthetic-hub-100`). Scale fixtures and the **props_embedding** profile that share a bench `namespace` with siblings use **`portfolio_namespace`** on the profile so ingest does not clobber the portfolio DB ([`discover_export.py`](../src/acg/discover_export.py)).

## Checklist

1. **ACG golden** — regenerate and commit:
   ```bash
   pytest -q tests/test_discover_portfolio.py
   python eval/check_discover_portfolio_golden.py
   python eval/check_discover_portfolio_profiles.py
   ```
2. **TraceBench** — copy or regenerate `examples/acg/summary-portfolio.json` in [TraceBench](https://github.com/Rajkumar-Ravichandran/TraceBench) (merged via PR; sketch import smoke must pass).
3. **KGA** — `python eval/build_acg_discover_summary.py --portfolio` with `ACG_REPO` pointing at this repo; `tests/test_build_acg_discover_summary.py` expects `total_tasks >= 21`.
4. **Hub** — `github-portfolio/EVAL_STACK.md`, `PORTFOLIO_INDEX.md`, optional `TREND_LEDGER.jsonl` row ([HUB_SYNC.md](HUB_SYNC.md)).
5. **README / PLAN** — update the stated task count and release pointer.

## Local verifier (optional sibling checkout)

```bash
export ACG_TRACE_BENCH_ROOT=/path/to/TraceBench   # optional
export ACG_KGA_ROOT=/path/to/knowledge-graph-data-agent   # optional
python eval/check_portfolio_upstream.py
# strict (matches GitHub workflow):
python eval/check_portfolio_upstream.py --require-tracebench --require-kga \
  --tracebench-summary /path/to/TraceBench/examples/acg/summary-portfolio.json \
  --kga-root /path/to/knowledge-graph-data-agent
```

Default: if `../TraceBench-sequence-benchmark-current/examples/acg/summary-portfolio.json` exists beside this repo’s parent folder, it is compared to the live ACG generator.

**GitHub Actions:** workflow [**portfolio-upstream**](../.github/workflows/portfolio-upstream.yml) runs on every **`v*` tag** and via `workflow_dispatch` — clones TraceBench + KGA and runs `check_portfolio_upstream.py --require-tracebench --require-kga`. When TraceBench summary is present, checker requires **full JSON parity** with `examples/discover/summary-portfolio.json` (not task count alone). Default PR CI does not check out sibling repos.

## Tests

- `tests/test_discover_portfolio.py` — golden byte parity, **30** tasks, `failed_tasks == 0`.
- `tests/test_check_discover_portfolio_profiles.py` — manifest ↔ golden structure gate + published_metrics FTS/hybrid tier coverage per profile.
- `tests/test_discover_portfolio_namespace.py` — `portfolio_namespace` isolation for co-located synthetic hubs.
- `tests/test_portfolio_upstream_parity.py` — runs upstream check when TraceBench summary is present on disk.