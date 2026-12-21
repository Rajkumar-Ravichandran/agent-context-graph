from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from acg.bench import (
    run_all_fixtures_bench,
    run_all_fixtures_embedding_bench,
    run_sketch_bench,
)

ROOT = Path(__file__).resolve().parents[1]
PROPS_PATH = ROOT / "data" / "benchmarks" / "published_metrics_props.json"


def test_bench_report_with_props_tier_matches_published(tmp_path: Path) -> None:
    if not PROPS_PATH.is_file():
        return
    report = {
        **run_sketch_bench(),
        "all_fixtures": run_all_fixtures_bench(include_scale=True, include_props_embedding=True),
        "all_fixtures_hybrid_embedding": run_all_fixtures_embedding_bench(
            include_scale=True,
            include_props_embedding=True,
        ),
    }
    out = tmp_path / "bench.json"
    out.write_text(json.dumps(report), encoding="utf-8")
    check = subprocess.run(
        [
            sys.executable,
            str(ROOT / "eval" / "check_bench_report.py"),
            str(out),
            "--include-scale",
            "--include-props-embedding",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert check.returncode == 0, check.stderr