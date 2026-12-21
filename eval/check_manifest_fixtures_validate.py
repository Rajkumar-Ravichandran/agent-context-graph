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


def main() -> int:
    manifest = load_manifest()
    errors: list[str] = []
    checked: list[str] = []
    for fixture in iter_manifest_fixtures(
        manifest,
        include_scale=True,
        include_props_embedding=True,
    ):
        rel = fixture["path"]
        path = ROOT / rel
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
            checked.append(fixture["id"])
        except (ValueError, json.JSONDecodeError) as exc:
            errors.append(f"{fixture['id']!r} ({rel}): {exc}")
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