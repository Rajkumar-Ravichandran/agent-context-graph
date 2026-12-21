from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_check_published_metrics_files_ok() -> None:
    proc = subprocess.run(
        [sys.executable, str(ROOT / "eval" / "check_published_metrics_files.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    out = json.loads(proc.stdout)
    assert out["status"] == "ok"
    assert out["files_checked"] == 3


def test_check_published_metrics_files_detects_bad_json(tmp_path: Path) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text("{", encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(ROOT / "eval" / "check_published_metrics_files.py"), str(bad)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 1


def test_published_metrics_checker_validates_props_tier(tmp_path: Path) -> None:
    doc = {
        "schema_version": 1,
        "min_recall_at_gold": 0.66,
        "tier": "wrong",
        "embedding_provider": "props-supplied-v1",
        "fixtures": {
            "x": {"recall_at_gold": 1.0},
        },
        "fixtures_hybrid_embedding": {
            "x": {"recall_at_gold": 1.0, "use_embedding": True},
        },
    }
    path = tmp_path / "published_metrics_props.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(ROOT / "eval" / "check_published_metrics_files.py"), str(path)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 1
    assert "props_embedding" in proc.stderr


def test_published_metrics_checker_validates_scale_tier(tmp_path: Path) -> None:
    doc = {
        "schema_version": 1,
        "min_recall_at_gold": 0.66,
        "tier": "default",
        "fixtures": {
            "synthetic-hub-60": {"recall_at_gold": 1.0, "task": "x"},
        },
        "fixtures_hybrid_embedding": {
            "synthetic-hub-60": {"recall_at_gold": 1.0, "task": "x", "use_embedding": True},
        },
    }
    path = tmp_path / "published_metrics_scale.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(ROOT / "eval" / "check_published_metrics_files.py"), str(path)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 1
    assert "tier must be scale" in proc.stderr


def test_published_metrics_checker_requires_default_hybrid_block(tmp_path: Path) -> None:
    doc = {
        "schema_version": 2,
        "min_recall_at_gold": 0.66,
        "fixtures": {"a": {"recall_at_gold": 1.0}},
    }
    path = tmp_path / "published_metrics.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(ROOT / "eval" / "check_published_metrics_files.py"), str(path)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 1
    assert "fixtures_hybrid_embedding" in proc.stderr


def test_published_metrics_checker_manifest_fixture_align(tmp_path: Path) -> None:
    doc = {
        "schema_version": 2,
        "min_recall_at_gold": 0.66,
        "fixtures": {"not-in-manifest": {"recall_at_gold": 1.0}},
        "fixtures_hybrid_embedding": {
            "not-in-manifest": {"recall_at_gold": 1.0, "use_embedding": True},
        },
        "sketch_with_embedding": {"recall_at_gold": 1.0, "use_embedding": True},
    }
    path = tmp_path / "published_metrics.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(ROOT / "eval" / "check_published_metrics_files.py"), str(path)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 1
    assert "manifest default tier" in proc.stderr


def test_published_metrics_checker_manifest_task_align(tmp_path: Path) -> None:
    manifest_fixture = json.loads(
        (ROOT / "data/benchmarks/manifest.json").read_text(encoding="utf-8")
    )["fixtures"][0]
    fid = manifest_fixture["id"]
    doc = {
        "schema_version": 2,
        "min_recall_at_gold": 0.66,
        "fixtures": {fid: {"recall_at_gold": 1.0, "task": "wrong task"}},
        "fixtures_hybrid_embedding": {
            fid: {"recall_at_gold": 1.0, "task": manifest_fixture["task"], "use_embedding": True},
        },
        "sketch_with_embedding": {"recall_at_gold": 1.0, "use_embedding": True},
    }
    # pad with other default fixtures so id set matches manifest default tier
    for fx in json.loads((ROOT / "data/benchmarks/manifest.json").read_text())["fixtures"]:
        if fx.get("tier") in ("scale", "props_embedding"):
            continue
        if fx["id"] not in doc["fixtures"]:
            doc["fixtures"][fx["id"]] = {
                "recall_at_gold": 1.0,
                "task": fx["task"],
            }
            doc["fixtures_hybrid_embedding"][fx["id"]] = {
                "recall_at_gold": 1.0,
                "task": fx["task"],
                "use_embedding": True,
            }
    path = tmp_path / "published_metrics.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(ROOT / "eval" / "check_published_metrics_files.py"), str(path)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 1
    assert "task" in proc.stderr