# Release v0.3.13 — bench recall CI parity

Apache-2.0 · local-first agent context graph · December 2026

## Highlights

- **`eval/check_bench_report.py`** — CI and `ci_smoke.sh` fail when `acg bench` JSON drifts from [`published_metrics.json`](../data/benchmarks/published_metrics.json).
- **`bench-scale` job** (main + `v*` tags) — `acg bench --include-scale` checked against [`published_metrics_scale.json`](../data/benchmarks/published_metrics_scale.json).
- **v0.3.12** (included in this line): wheel ships `discover_profiles.json`; optional PyPI publish workflow — [PUBLISHING.md](PUBLISHING.md).
- **`__version__`** aligned with `pyproject.toml` (importable `acg.__version__`).

Prior spine unchanged: **7 default** + **scale** benches, **21-task** discover portfolio, hybrid **`acg-hash-v1`**, forbidden naming CI, portfolio golden drift gate.

## CI gates (39 pytest + workflow)

| Gate | Artifact / command |
|------|---------------------|
| Default recall parity | `acg bench` → `check_bench_report.py` |
| Scale recall parity | `acg bench --include-scale` → `--include-scale` |
| Discover | `export-discover` + portfolio golden |
| Policy | `check_forbidden_naming.py` |

See [CI.md](CI.md), [ROADMAP.md](ROADMAP.md) phases W–X.

## Upgrade

```bash
pip install -e ".[dev]"
./scripts/ci_smoke.sh
```

## Integrations

Same as [RELEASE_v0.3.11.md](RELEASE_v0.3.11.md) — TraceBench portfolio sketch, KGA `build_acg_discover_summary.py --portfolio`.