# Release v0.3.14 — hybrid embedding bench CI parity

Apache-2.0 · local-first agent context graph · December 2026

## Highlights

- **`all_fixtures_hybrid_embedding`** in `acg bench` JSON — every default fixture rerun with `acg-hash-v1` fusion.
- CI **`check_bench_report.py`** pins **14** default recall rows (7 FTS + 7 hybrid) against `published_metrics.json`.
- Scale workflow job checks hybrid rows in `published_metrics_scale.json` with `acg bench --include-scale`.
- Tag **`publish`** workflow: wheel build + `twine check` on every `v*` tag (no PyPI secrets required).

Prior spine: **21-task** discover portfolio, portfolio golden drift, forbidden naming CI — [RELEASE_v0.3.11.md](RELEASE_v0.3.11.md).

## Upgrade

```bash
pip install -e ".[dev]"
./scripts/ci_smoke.sh
acg bench | python eval/check_bench_report.py /dev/stdin   # use tee in practice
```

Faster local FTS-only (not CI-complete): `acg bench --fts-only` ([v0.3.15+](CHANGELOG.md)).

## Docs

- [EMBEDDINGS.md](EMBEDDINGS.md#bench--published-metrics)
- [CI.md](CI.md)
- [PUBLISHING.md](PUBLISHING.md)