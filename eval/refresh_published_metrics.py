#!/usr/bin/env python3
"""Rewrite published metrics JSON from current acg bench output."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from acg.bench import (  # noqa: E402
    iter_manifest_fixtures,
    load_manifest,
    run_all_fixtures_bench,
    run_all_fixtures_embedding_bench,
    run_sketch_bench,
)


def _props_fixture_ids(manifest: dict) -> set[str]:
    return {
        f["id"]
        for f in iter_manifest_fixtures(manifest, include_props_embedding=True)
        if f.get("tier") == "props_embedding"
    }


def _scale_fixture_ids(manifest: dict) -> set[str]:
    return {f["id"] for f in manifest["fixtures"] if f.get("tier") == "scale"}


def _slim(row: dict) -> dict:
    return {
        "gold_count": row["gold_count"],
        "node_count": row["node_count"],
        "recall_at_gold": row["recall_at_gold"],
        "task": row["task"],
        "use_embedding": row["use_embedding"],
    }


def _write_payload(path: Path, payload: dict[str, object]) -> None:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _sync_packaged_published_benchmarks() -> None:
    import shutil

    names = (
        "published_metrics.json",
        "published_metrics_scale.json",
        "published_metrics_props.json",
        "baselines.json",
        "baselines_scale.json",
        "baselines_props.json",
        "RECALL_REPORT.md",
    )
    src_dir = ROOT / "data" / "benchmarks"
    dst_dir = ROOT / "src" / "acg" / "published_benchmarks"
    dst_dir.mkdir(parents=True, exist_ok=True)
    for name in names:
        shutil.copy2(src_dir / name, dst_dir / name)


def _refresh_recall_report() -> None:
    from acg.recall_report import build_all_tiers_report, format_report

    report = build_all_tiers_report(ROOT)
    format_report(report, fmt="markdown", use_default_out=True, root=ROOT)
    _sync_packaged_published_benchmarks()
    checker = ROOT / "eval" / "check_published_recall_report.py"
    proc = subprocess.run(
        [sys.executable, str(checker)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        sys.stderr.write(proc.stderr or proc.stdout)
        raise SystemExit(1)


def _verify_written(paths: list[Path]) -> None:
    checker = ROOT / "eval" / "check_published_metrics_files.py"
    proc = subprocess.run(
        [sys.executable, str(checker), *[str(p) for p in paths]],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        sys.stderr.write(proc.stderr or proc.stdout)
        raise SystemExit(1)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--include-scale",
        action="store_true",
        help="also refresh data/benchmarks/published_metrics_scale.json",
    )
    parser.add_argument(
        "--include-props-embedding",
        action="store_true",
        help="also refresh data/benchmarks/published_metrics_props.json",
    )
    parser.add_argument(
        "--skip-recall-report",
        action="store_true",
        help="do not rewrite data/benchmarks/RECALL_REPORT.md",
    )
    args = parser.parse_args()
    manifest = load_manifest()

    all_fixtures = run_all_fixtures_bench(include_scale=False)
    all_emb = run_all_fixtures_embedding_bench(include_scale=False)
    sketch = run_sketch_bench()
    payload = {
        "schema_version": 2,
        "published_at": date.today().isoformat(),
        "min_recall_at_gold": all_fixtures["min_recall_at_gold"],
        "fixtures": {fid: _slim(m) for fid, m in all_fixtures["fixtures"].items()},
        "fixtures_hybrid_embedding": {
            fid: _slim(m) for fid, m in all_emb["fixtures"].items()
        },
        "sketch_with_embedding": _slim(sketch["with_embedding"]),
    }
    out = ROOT / "data" / "benchmarks" / "published_metrics.json"
    _write_payload(out, payload)
    written_paths: list[Path] = [out]
    written = [str(out)]

    if args.include_scale:
        scale_ft = run_all_fixtures_bench(include_scale=True)
        scale_emb = run_all_fixtures_embedding_bench(include_scale=True)
        scale_ids = _scale_fixture_ids(manifest)
        scale_payload = {
            "schema_version": 1,
            "published_at": date.today().isoformat(),
            "min_recall_at_gold": scale_ft["min_recall_at_gold"],
            "tier": "scale",
            "fixtures": {
                fid: _slim(m)
                for fid, m in scale_ft["fixtures"].items()
                if fid in scale_ids
            },
            "fixtures_hybrid_embedding": {
                fid: _slim(m)
                for fid, m in scale_emb["fixtures"].items()
                if fid in scale_ids
            },
        }
        scale_out = ROOT / "data" / "benchmarks" / "published_metrics_scale.json"
        _write_payload(scale_out, scale_payload)
        written_paths.append(scale_out)
        written.append(str(scale_out))

    if args.include_props_embedding:
        props_ids = _props_fixture_ids(manifest)
        props_ft = run_all_fixtures_bench(include_props_embedding=True)
        props_emb = run_all_fixtures_embedding_bench(include_props_embedding=True)
        props_payload = {
            "schema_version": 1,
            "published_at": date.today().isoformat(),
            "min_recall_at_gold": props_ft["min_recall_at_gold"],
            "tier": "props_embedding",
            "embedding_provider": "props-supplied-v1",
            "fixtures": {
                fid: _slim(m) for fid, m in props_ft["fixtures"].items() if fid in props_ids
            },
            "fixtures_hybrid_embedding": {
                fid: _slim(m)
                for fid, m in props_emb["fixtures"].items()
                if fid in props_ids
            },
        }
        props_out = ROOT / "data" / "benchmarks" / "published_metrics_props.json"
        _write_payload(props_out, props_payload)
        written_paths.append(props_out)
        written.append(str(props_out))

    _verify_written(written_paths)
    recall_md = str(ROOT / "data" / "benchmarks" / "RECALL_REPORT.md")
    if not args.skip_recall_report:
        _refresh_recall_report()
        written.append(recall_md)
    else:
        _sync_packaged_published_benchmarks()
    print(json.dumps({"status": "ok", "written": written}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())