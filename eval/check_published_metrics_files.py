#!/usr/bin/env python3
"""Fast sanity check: published_metrics*.json parse and share required keys."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_FILES = (
    ROOT / "data" / "benchmarks" / "published_metrics.json",
    ROOT / "data" / "benchmarks" / "published_metrics_scale.json",
    ROOT / "data" / "benchmarks" / "published_metrics_props.json",
)
REQUIRED_TOP = ("schema_version", "min_recall_at_gold", "fixtures")
MANIFEST = ROOT / "data" / "benchmarks" / "manifest.json"
TIER_BY_FILENAME = {
    "published_metrics.json": "default",
    "published_metrics_scale.json": "scale",
    "published_metrics_props.json": "props_embedding",
}


def load_manifest_by_id() -> dict[str, dict]:
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    by_id: dict[str, dict] = {}
    for fixture in data.get("fixtures", []):
        if isinstance(fixture, dict) and fixture.get("id"):
            by_id[str(fixture["id"])] = fixture
    return by_id


def manifest_fixture_ids_by_tier() -> dict[str, set[str]]:
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    tiers: dict[str, set[str]] = {
        "default": set(),
        "scale": set(),
        "props_embedding": set(),
    }
    for fixture in data.get("fixtures", []):
        if not isinstance(fixture, dict):
            continue
        fixture_id = fixture.get("id")
        if not fixture_id:
            continue
        tier = fixture.get("tier")
        if tier == "scale":
            tiers["scale"].add(fixture_id)
        elif tier == "props_embedding":
            tiers["props_embedding"].add(fixture_id)
        else:
            tiers["default"].add(fixture_id)
    return tiers


def _check_tasks(
    errors: list[str],
    path: Path,
    block: dict | None,
    manifest_by_id: dict[str, dict],
    *,
    label: str = "fixtures",
) -> None:
    if not isinstance(block, dict):
        return
    for fixture_id, row in block.items():
        if not isinstance(row, dict):
            continue
        manifest_row = manifest_by_id.get(fixture_id)
        if manifest_row is None:
            continue
        exp_task = manifest_row.get("task")
        if exp_task and row.get("task") != exp_task:
            errors.append(
                f"{path.name}: {label}[{fixture_id!r}] task "
                f"{row.get('task')!r} != manifest {exp_task!r}"
            )
        gold_ids = manifest_row.get("gold_ids")
        if isinstance(gold_ids, list) and "gold_count" in row:
            expected_gold = len(gold_ids)
            if row.get("gold_count") != expected_gold:
                errors.append(
                    f"{path.name}: {label}[{fixture_id!r}] gold_count "
                    f"{row.get('gold_count')!r} != manifest len(gold_ids)={expected_gold}"
                )


def check_file(
    path: Path,
    *,
    manifest_ids: dict[str, set[str]] | None = None,
    manifest_by_id: dict[str, dict] | None = None,
) -> list[str]:
    errors: list[str] = []
    if not path.is_file():
        return [f"missing file: {path.relative_to(ROOT)}"]
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"{path.name}: invalid JSON ({exc})"]
    if not isinstance(doc, dict):
        return [f"{path.name}: root must be object"]
    for key in REQUIRED_TOP:
        if key not in doc:
            errors.append(f"{path.name}: missing {key!r}")
    fixtures = doc.get("fixtures")
    hybrid = doc.get("fixtures_hybrid_embedding")
    if isinstance(fixtures, dict):
        for fixture_id, row in fixtures.items():
            if not isinstance(row, dict):
                errors.append(f"{path.name}: fixtures[{fixture_id!r}] not object")
                continue
            if "recall_at_gold" not in row:
                errors.append(f"{path.name}: fixtures[{fixture_id!r}] missing recall_at_gold")
    if hybrid is not None:
        if not isinstance(hybrid, dict):
            errors.append(f"{path.name}: fixtures_hybrid_embedding must be object")
        elif isinstance(fixtures, dict):
            base_ids = set(fixtures)
            hybrid_ids = set(hybrid)
            if base_ids != hybrid_ids:
                errors.append(
                    f"{path.name}: fixtures keys {sorted(base_ids)} != "
                    f"fixtures_hybrid_embedding keys {sorted(hybrid_ids)}"
                )
            for fixture_id, row in hybrid.items():
                if not isinstance(row, dict):
                    errors.append(
                        f"{path.name}: fixtures_hybrid_embedding[{fixture_id!r}] not object"
                    )
                    continue
                if row.get("use_embedding") is not True:
                    errors.append(
                        f"{path.name}: fixtures_hybrid_embedding[{fixture_id!r}] "
                        "must set use_embedding true"
                    )
    if path.name == "published_metrics_scale.json":
        if doc.get("tier") != "scale":
            errors.append(f"{path.name}: tier must be scale")
    if path.name == "published_metrics_props.json":
        if doc.get("tier") != "props_embedding":
            errors.append(f"{path.name}: tier must be props_embedding")
        if doc.get("embedding_provider") != "props-supplied-v1":
            errors.append(f"{path.name}: embedding_provider must be props-supplied-v1")
    if path.name == "published_metrics.json":
        if not isinstance(doc.get("fixtures_hybrid_embedding"), dict):
            errors.append(f"{path.name}: missing fixtures_hybrid_embedding object")
        sketch_emb = doc.get("sketch_with_embedding")
        if not isinstance(sketch_emb, dict):
            errors.append(f"{path.name}: missing sketch_with_embedding object")
        elif sketch_emb.get("use_embedding") is not True:
            errors.append(f"{path.name}: sketch_with_embedding must set use_embedding true")
        elif manifest_by_id:
            sketch_fixture = manifest_by_id.get("auth-middleware")
            if sketch_fixture:
                exp_task = sketch_fixture.get("task")
                if exp_task and sketch_emb.get("task") != exp_task:
                    errors.append(
                        f"{path.name}: sketch_with_embedding task "
                        f"{sketch_emb.get('task')!r} != manifest {exp_task!r}"
                    )
                gold_ids = sketch_fixture.get("gold_ids")
                if (
                    isinstance(gold_ids, list)
                    and sketch_emb.get("gold_count") != len(gold_ids)
                ):
                    errors.append(
                        f"{path.name}: sketch_with_embedding gold_count "
                        f"{sketch_emb.get('gold_count')!r} != len(gold_ids)={len(gold_ids)}"
                    )
    tier_key = TIER_BY_FILENAME.get(path.name)
    if (
        tier_key
        and manifest_ids is not None
        and isinstance(fixtures, dict)
        and MANIFEST.is_file()
    ):
        expected = manifest_ids.get(tier_key, set())
        found = set(fixtures)
        if found != expected:
            errors.append(
                f"{path.name}: fixture ids {sorted(found)} != "
                f"manifest {tier_key} tier {sorted(expected)}"
            )
    if manifest_by_id and MANIFEST.is_file():
        _check_tasks(errors, path, fixtures if isinstance(fixtures, dict) else None, manifest_by_id)
        _check_tasks(
            errors,
            path,
            hybrid if isinstance(hybrid, dict) else None,
            manifest_by_id,
            label="fixtures_hybrid_embedding",
        )
    if path.name in TIER_BY_FILENAME and MANIFEST.is_file():
        manifest_min = json.loads(MANIFEST.read_text(encoding="utf-8")).get(
            "min_recall_at_gold"
        )
        doc_min = doc.get("min_recall_at_gold")
        if manifest_min is not None and doc_min != manifest_min:
            errors.append(
                f"{path.name}: min_recall_at_gold {doc_min!r} != manifest {manifest_min!r}"
            )
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "paths",
        nargs="*",
        type=Path,
        help="defaults to all published_metrics*.json under data/benchmarks/",
    )
    args = parser.parse_args()
    paths = list(args.paths) if args.paths else list(DEFAULT_FILES)
    errors: list[str] = []
    manifest_ids = manifest_fixture_ids_by_tier() if MANIFEST.is_file() else None
    manifest_by_id = load_manifest_by_id() if MANIFEST.is_file() else None
    for path in paths:
        errors.extend(
            check_file(path, manifest_ids=manifest_ids, manifest_by_id=manifest_by_id)
        )
    if errors:
        print(json.dumps({"status": "error", "errors": errors}), file=sys.stderr)
        return 1
    print(json.dumps({"status": "ok", "files_checked": len(paths)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())