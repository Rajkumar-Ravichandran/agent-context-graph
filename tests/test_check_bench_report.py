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
SCALE_PATH = ROOT / "data" / "benchmarks" / "published_metrics_scale.json"


def test_ci_bench_report_matches_published_metrics(tmp_path: Path) -> None:
    report = {
        **run_sketch_bench(),
        "all_fixtures": run_all_fixtures_bench(),
        "all_fixtures_hybrid_embedding": run_all_fixtures_embedding_bench(),
    }
    out = tmp_path / "bench.json"
    out.write_text(json.dumps(report), encoding="utf-8")
    check = subprocess.run(
        [sys.executable, str(ROOT / "eval" / "check_bench_report.py"), str(out)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert check.returncode == 0, check.stderr
    payload = json.loads(check.stdout)
    assert payload["status"] == "ok"


def test_scale_bench_report_matches_published_metrics_scale(tmp_path: Path) -> None:
    if not SCALE_PATH.is_file():
        return
    report = {
        **run_sketch_bench(),
        "all_fixtures": run_all_fixtures_bench(include_scale=True),
        "all_fixtures_hybrid_embedding": run_all_fixtures_embedding_bench(
            include_scale=True,
        ),
    }
    out = tmp_path / "bench-scale.json"
    out.write_text(json.dumps(report), encoding="utf-8")
    check = subprocess.run(
        [
            sys.executable,
            str(ROOT / "eval" / "check_bench_report.py"),
            str(out),
            "--include-scale",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert check.returncode == 0, check.stderr