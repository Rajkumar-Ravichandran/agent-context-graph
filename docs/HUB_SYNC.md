# Portfolio hub sync (local `github-portfolio/`)

ACG is the eval-spine companion to the top-six repos. After a tagged milestone on `main`:

1. Update companion blurb in `github-portfolio/PORTFOLIO_INDEX.md` (version + headline gates).
2. Append a row to `github-portfolio/TREND_LEDGER.jsonl`:

```bash
python scripts/print_hub_trend_row.py \
  "21-task discover portfolio, scale benches, CI golden drift" \
  >> /path/to/github-portfolio/TREND_LEDGER.jsonl
```

3. Refresh `github-portfolio/EVAL_STACK.md` ACG row if gates changed (discover tasks, bench count, builders).
4. If discover **task count** changed, run [PORTFOLIO_UPSTREAM.md](PORTFOLIO_UPSTREAM.md) (TraceBench + KGA parity).

Hub files are maintained beside the portfolio workspace; they are not vendored into this repository.