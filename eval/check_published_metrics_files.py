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


def check_file(path: Path) -> list[str]:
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
    for path in paths:
        errors.extend(check_file(path))
    if errors:
        print(json.dumps({"status": "error", "errors": errors}), file=sys.stderr)
        return 1
    print(json.dumps({"status": "ok", "files_checked": len(paths)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())