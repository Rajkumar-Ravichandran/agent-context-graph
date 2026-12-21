# Release v0.3.19 — props_embedding published metrics

December 2026 · Apache-2.0

## Highlights

- **[`published_metrics_props.json`](../data/benchmarks/published_metrics_props.json)** — pinned FTS + hybrid recalls for `auth-middleware-props-supplied` (`props-supplied-v1`).
- CI job **`bench-props`**: `acg bench --include-props-embedding` + `check_bench_report.py --include-props-embedding`.
- Maintainer refresh: `python eval/refresh_published_metrics.py --include-props-embedding`.

Default seven-fixture bench and **21-task** discover scope unchanged.

## Verify

```bash
./scripts/ci_smoke.sh
acg bench --include-props-embedding | python eval/check_bench_report.py /dev/stdin --include-props-embedding
```

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.19` — see [RELEASE_v0.3.17.md](RELEASE_v0.3.17.md).