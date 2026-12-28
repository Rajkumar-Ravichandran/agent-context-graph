# Local verification

This repository has no GitHub Actions workflows. Run checks from the repository root.

## Core checks

Install the development dependencies, then run the local smoke suite:

```bash
pip install -e ".[dev]"
./scripts/ci_smoke.sh
```

The script runs `pytest -q` (**321+ tests**), published-metric and recall checks, fixture validation, default and
props-embedding benchmarks, and discover-export parity checks. It writes temporary reports and
databases under `/tmp`.

Run scale checks when you change scale fixtures or their baselines:

```bash
ACG_BENCH_INCLUDE_SCALE=1 pytest tests/test_scale_fixtures.py -q
acg bench --include-scale > /tmp/acg-bench-scale.json
python eval/check_bench_report.py /tmp/acg-bench-scale.json --include-scale
```

Run upstream portfolio parity when you change discover profiles or their summary:

```bash
python eval/check_portfolio_upstream.py \
  --require-tracebench --require-kga \
  --tracebench-summary /path/to/TraceBench/examples/acg/summary-portfolio.json \
  --kga-root /path/to/knowledge-graph-data-agent
```

## Package checks

Build and check a wheel locally with:

```bash
pip install build twine
./scripts/build_wheel_smoke.sh
```

This command builds the package, checks the wheel, installs it, and runs packaged-data tests.
Use an isolated virtual environment when you run it.

## Release checks

Run the local release checklist on the release commit:

```bash
./scripts/tag_release_checklist.sh
```

GitHub Releases and package uploads remain manual. This repository does not run hosted
automation for tests, releases, or uploads.
