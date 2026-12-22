#!/usr/bin/env python3
"""Policy ladder JSONL files biject with policy_ladder.PRESETS (Q3 factory gate)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from acg.bench import fixture_jsonl_path, load_manifest  # noqa: E402
from acg.policy_ladder import PRESETS, generate_rows  # noqa: E402


def main() -> int:
    manifest = load_manifest()
    by_id = {f["id"]: f for f in manifest["fixtures"]}
    errors: list[str] = []
    preset_ids = set(PRESETS.keys())
    for fid in sorted(preset_ids):
        if fid not in by_id:
            errors.append(f"preset {fid!r} missing from manifest")
            continue
        path = fixture_jsonl_path(by_id[fid], ROOT)
        if not path.is_file():
            errors.append(f"{fid}: missing JSONL at {path}")
            continue
        on_disk = [
            json.loads(line)
            for line in path.read_text(encoding="utf-8").strip().splitlines()
            if line.strip()
        ]
        if on_disk != generate_rows(PRESETS[fid]):
            errors.append(f"{fid}: JSONL stale vs PRESET (run scripts/generate_policy_ladder.py)")

    unregistered = sorted(
        fid
        for fid, row in by_id.items()
        if fid.endswith("-ladder")
        and row.get("tier") != "scale"
        and fid not in preset_ids
        and fid not in ("incident-ladder", "release-train")
    )

    if errors:
        print(json.dumps({"status": "error", "errors": errors}), file=sys.stderr)
        return 1
    print(
        json.dumps(
            {
                "status": "ok",
                "policy_ladder_presets": len(preset_ids),
                "preset_ids": sorted(preset_ids),
                "unregistered_policy_ladders": len(unregistered),
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())