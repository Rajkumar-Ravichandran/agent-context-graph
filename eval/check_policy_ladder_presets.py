#!/usr/bin/env python3
"""Policy ladder JSONL files biject with policy_ladder.PRESETS (Q3 factory gate)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from acg.bench import fixture_jsonl_path, load_manifest  # noqa: E402
from acg.policy_ladder import generate_rows, is_policy_ladder_fixture, policy_ladder_presets  # noqa: E402


def _normalized(rows: list[dict]) -> list[dict]:
    return sorted(rows, key=lambda r: (str(r.get("record_type")), str(r.get("id", ""))))


def main() -> int:
    manifest = load_manifest()
    by_id = {f["id"]: f for f in manifest["fixtures"]}
    presets = policy_ladder_presets(ROOT)
    errors: list[str] = []
    ladder_ids = sorted(presets.keys())
    for fid in ladder_ids:
        fixture = by_id[fid]
        path = fixture_jsonl_path(fixture, ROOT)
        if not path.is_file():
            errors.append(f"{fid}: missing JSONL at {path}")
            continue
        on_disk = [
            json.loads(line)
            for line in path.read_text(encoding="utf-8").strip().splitlines()
            if line.strip()
        ]
        if _normalized(on_disk) != _normalized(generate_rows(presets[fid])):
            errors.append(f"{fid}: JSONL stale vs template (run scripts/generate_policy_ladder.py)")

    manifest_ladder_ids = sorted(
        str(f["id"]) for f in manifest["fixtures"] if is_policy_ladder_fixture(f)
    )
    if set(manifest_ladder_ids) != set(ladder_ids):
        errors.append(
            f"policy ladder manifest/preset mismatch: manifest={manifest_ladder_ids!r} presets={ladder_ids!r}"
        )
    unregistered: list[str] = []

    if errors:
        print(json.dumps({"status": "error", "errors": errors}), file=sys.stderr)
        return 1
    print(
        json.dumps(
            {
                "status": "ok",
                "policy_ladder_presets": len(ladder_ids),
                "preset_ids": ladder_ids,
                "unregistered_policy_ladders": len(unregistered),
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())