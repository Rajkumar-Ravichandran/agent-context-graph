#!/usr/bin/env python3
"""Validate every bench manifest JSONL with strict edges (eval-gated graph quality)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from acg.bench import iter_manifest_fixtures, load_manifest  # noqa: E402
from acg.validate import validate_jsonl_file  # noqa: E402


def node_ids_in_jsonl(path: Path) -> set[str]:
    ids: set[str] = set()
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        row = json.loads(line)
        if row.get("record_type", "node") == "edge":
            continue
        node_id = row.get("id")
        if isinstance(node_id, str):
            ids.add(node_id)
    return ids


def collect_fixture_validation_errors(
    manifest: dict,
    root: Path,
    *,
    include_scale: bool = True,
    include_props_embedding: bool = True,
) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    checked: list[str] = []
    for fixture in iter_manifest_fixtures(
        manifest,
        include_scale=include_scale,
        include_props_embedding=include_props_embedding,
    ):
        rel = fixture["path"]
        path = root / rel
        if not path.is_file():
            errors.append(f"missing fixture file {rel} for {fixture['id']!r}")
            continue
        ns = fixture["namespace"]
        per_line = bool(fixture.get("multi_namespace"))
        try:
            validate_jsonl_file(
                path,
                namespace=ns,
                strict_edges=True,
                per_line_namespace=per_line,
            )
        except (ValueError, json.JSONDecodeError) as exc:
            errors.append(f"{fixture['id']!r} ({rel}): {exc}")
            continue
        gold_ids = fixture.get("gold_ids")
        if isinstance(gold_ids, list):
            node_ids = node_ids_in_jsonl(path)
            missing = sorted(set(gold_ids) - node_ids)
            if missing:
                errors.append(f"{fixture['id']!r}: gold_ids missing from JSONL nodes: {missing}")
                continue
        checked.append(fixture["id"])
    return checked, errors


def main() -> int:
    checked, errors = collect_fixture_validation_errors(load_manifest(), ROOT)
    if errors:
        print(
            json.dumps({"status": "error", "checked": checked, "errors": errors}, indent=2),
            file=sys.stderr,
        )
        return 1
    print(json.dumps({"status": "ok", "fixtures_checked": len(checked), "fixture_ids": checked}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())