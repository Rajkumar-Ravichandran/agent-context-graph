#!/usr/bin/env python3
"""Ensure baselines*.json fixture ids match manifest tiers (no pytest required)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from acg.bench import iter_manifest_fixtures, load_manifest  # noqa: E402

BENCH_DIR = ROOT / "data" / "benchmarks"


def _default_ids(manifest: dict) -> set[str]:
    return {f["id"] for f in iter_manifest_fixtures(manifest, include_scale=False)}


def _scale_ids(manifest: dict) -> set[str]:
    return {f["id"] for f in manifest["fixtures"] if f.get("tier") == "scale"}


def _props_ids(manifest: dict) -> set[str]:
    return {f["id"] for f in manifest["fixtures"] if f.get("tier") == "props_embedding"}


def _check_file(path: Path, expected: set[str], label: str, min_recall: float) -> list[str]:
    errors: list[str] = []
    if not path.is_file():
        return [f"missing {path}"]
    doc = json.loads(path.read_text(encoding="utf-8"))
    floors: dict[str, float] = doc.get("fixtures", {})
    baseline_ids = set(floors)
    missing = sorted(expected - baseline_ids)
    extra = sorted(baseline_ids - expected)
    if missing:
        errors.append(f"{label}: missing fixtures {missing}")
    if extra:
        errors.append(f"{label}: extra ids not in tier {extra}")
    for fid, floor in floors.items():
        if floor < min_recall:
            errors.append(f"{label}: {fid} floor {floor} < min_recall {min_recall}")
    return errors


def main() -> int:
    manifest = load_manifest()
    min_recall = float(manifest.get("min_recall_at_gold", 0.66))
    errors: list[str] = []
    errors.extend(
        _check_file(
            BENCH_DIR / "baselines.json",
            _default_ids(manifest),
            "baselines.json",
            min_recall,
        )
    )
    errors.extend(
        _check_file(
            BENCH_DIR / "baselines_scale.json",
            _scale_ids(manifest),
            "baselines_scale.json",
            min_recall,
        )
    )
    errors.extend(
        _check_file(
            BENCH_DIR / "baselines_props.json",
            _props_ids(manifest),
            "baselines_props.json",
            min_recall,
        )
    )
    if errors:
        print(json.dumps({"status": "error", "errors": errors}, indent=2), file=sys.stderr)
        return 1
    print(
        json.dumps(
            {
                "status": "ok",
                "default_fixtures": len(_default_ids(manifest)),
                "scale_fixtures": len(_scale_ids(manifest)),
                "props_fixtures": len(_props_ids(manifest)),
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())