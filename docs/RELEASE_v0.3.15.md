# Release v0.3.15 — maintainer ergonomics

Apache-2.0 · December 2026

## Highlights

- **`acg bench --fts-only`** — skip hybrid embedding passes for faster local FTS recall checks; pair with `check_bench_report.py --fts-only`.
- **Portfolio upstream** — [PORTFOLIO_UPSTREAM.md](PORTFOLIO_UPSTREAM.md), `eval/check_portfolio_upstream.py`, and **`portfolio-upstream`** GitHub workflow (TraceBench + KGA task-count parity).

Prior: [v0.3.14](RELEASE_v0.3.14.md) hybrid embedding CI gate · [v0.3.11](RELEASE_v0.3.11.md) portfolio spine.

## Upgrade

```bash
pip install -e ".[dev]"
./scripts/ci_smoke.sh
```