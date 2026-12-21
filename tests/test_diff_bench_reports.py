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


def _report() -> dict:
    return {
        **run_sketch_bench(),
        "all_fixtures": run_all_fixtures_bench(),
        "all_fixtures_hybrid_embedding": run_all_fixtures_embedding_bench(),
    }


def test_diff_bench_reports_no_drift(tmp_path: Path) -> None:
    a = tmp_path / "a.json"
    b = tmp_path / "b.json"
    payload = _report()
    a.write_text(json.dumps(payload), encoding="utf-8")
    b.write_text(json.dumps(payload), encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(ROOT / "eval" / "diff_bench_reports.py"), str(a), str(b)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    out = json.loads(proc.stdout)
    assert out["status"] == "ok"
    assert out["changes"] == {}


def test_diff_bench_reports_detects_recall_change(tmp_path: Path) -> None:
    base = _report()
    cand = json.loads(json.dumps(base))
    fid = next(iter(cand["all_fixtures"]["fixtures"]))
    cand["all_fixtures"]["fixtures"][fid]["recall_at_gold"] = 0.0
    a = tmp_path / "base.json"
    b = tmp_path / "cand.json"
    a.write_text(json.dumps(base), encoding="utf-8")
    b.write_text(json.dumps(cand), encoding="utf-8")
    proc = subprocess.run(
        [
            sys.executable,
            str(ROOT / "eval" / "diff_bench_reports.py"),
            str(a),
            str(b),
            "--fail-on-drift",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 1
    out = json.loads(proc.stdout)
    assert fid in out["changes"]


def test_diff_bench_reports_detects_hybrid_recall_change(tmp_path: Path) -> None:
    base = _report()
    cand = json.loads(json.dumps(base))
    fid = next(iter(cand["all_fixtures_hybrid_embedding"]["fixtures"]))
    cand["all_fixtures_hybrid_embedding"]["fixtures"][fid]["recall_at_gold"] = 0.0
    a = tmp_path / "base.json"
    b = tmp_path / "cand.json"
    a.write_text(json.dumps(base), encoding="utf-8")
    b.write_text(json.dumps(cand), encoding="utf-8")
    proc = subprocess.run(
        [
            sys.executable,
            str(ROOT / "eval" / "diff_bench_reports.py"),
            str(a),
            str(b),
            "--fail-on-drift",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 1
    out = json.loads(proc.stdout)
    assert f"hybrid:{fid}" in out["changes"]