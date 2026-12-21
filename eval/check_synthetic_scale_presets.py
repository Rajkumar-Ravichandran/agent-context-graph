#!/usr/bin/env python3
"""Scale-tier synthetic benches: manifest fixtures biject with hub-* PRESETS."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from acg.bench import fixture_jsonl_path, load_manifest  # noqa: E402
from acg.synthetic_bench import PRESETS, generate_rows, render_jsonl  # noqa: E402


def _scale_manifest_ids(manifest: dict) -> set[str]:
    out: set[str] = set()
    for fixture in manifest.get("fixtures", []):
        if fixture.get("tier") == "scale" and fixture.get("synthetic") is True:
            fid = fixture.get("id")
            if isinstance(fid, str):
                out.add(fid)
    return out


def _preset_fixture_ids() -> set[str]:
    return {spec.fixture_id for name, spec in PRESETS.items() if name.startswith("hub-") and name != "hub-40"}


def main() -> int:
    manifest = load_manifest()
    scale_ids = _scale_manifest_ids(manifest)
    preset_ids = _preset_fixture_ids()
    errors: list[str] = []
    missing_presets = sorted(scale_ids - preset_ids)
    extra_presets = sorted(preset_ids - scale_ids)
    if missing_presets:
        errors.append(f"scale manifest fixtures missing hub PRESETS: {missing_presets}")
    if extra_presets:
        errors.append(f"hub PRESETS missing scale manifest fixture: {extra_presets}")

    preset_by_fixture = {spec.fixture_id: (name, spec) for name, spec in PRESETS.items()}
    for fid in sorted(scale_ids):
        fixture = next(f for f in manifest["fixtures"] if f["id"] == fid)
        preset_name, spec = preset_by_fixture[fid]
        if int(fixture.get("seed", -1)) != spec.seed:
            errors.append(f"{fid}: manifest seed {fixture.get('seed')!r} != preset {spec.seed}")
        path = fixture_jsonl_path(fixture, ROOT)
        if not path.is_file():
            errors.append(f"{fid}: missing JSONL at {path}")
            continue
        expected = render_jsonl(generate_rows(spec))
        if path.read_text(encoding="utf-8") != expected:
            errors.append(f"{fid}: JSONL stale vs preset {preset_name!r} (regenerate generate_synthetic_bench.py)")

    if errors:
        print(json.dumps({"status": "error", "errors": errors}), file=sys.stderr)
        return 1
    print(
        json.dumps(
            {
                "status": "ok",
                "scale_synthetic_fixtures": len(scale_ids),
                "fixture_ids": sorted(scale_ids),
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())