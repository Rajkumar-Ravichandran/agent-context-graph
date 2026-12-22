#!/usr/bin/env python3
"""Enforce eval expansion caps unless release explicitly opts in (Q4)."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from acg.bench import iter_manifest_fixtures, load_manifest  # noqa: E402
from acg.synthetic_bench import PRESETS as SCALE_PRESETS  # noqa: E402

POLICY_PATH = ROOT / "data" / "benchmarks" / "release_policy.json"


def _default_fixture_count(manifest: dict) -> int:
    return len(list(iter_manifest_fixtures(manifest, include_scale=False)))


def _max_scale_hub_seed() -> int:
    seeds = [
        spec.seed
        for name, spec in SCALE_PRESETS.items()
        if name.startswith("hub-") and name != "hub-40"
    ]
    return max(seeds) if seeds else 0


def main() -> int:
    policy = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
    manifest = load_manifest()
    default_count = _default_fixture_count(manifest)
    scale_max = _max_scale_hub_seed()
    cap_default = int(policy["default_fixture_cap"])
    cap_scale = int(policy["scale_hub_seed_cap"])
    errors: list[str] = []

    if default_count > cap_default:
        if os.environ.get("ALLOW_DEFAULT_FIXTURE_BUMP") != "1":
            errors.append(
                f"default fixtures {default_count} > cap {cap_default}; "
                "set ALLOW_DEFAULT_FIXTURE_BUMP=1 to ship expansion"
            )
    if scale_max > cap_scale:
        if os.environ.get("ALLOW_SCALE_BUMP") != "1":
            errors.append(
                f"scale hub seed {scale_max} > cap {cap_scale}; "
                "set ALLOW_SCALE_BUMP=1 to ship scale expansion"
            )

    if errors:
        print(json.dumps({"status": "error", "errors": errors}), file=sys.stderr)
        return 1
    print(
        json.dumps(
            {
                "status": "ok",
                "default_fixtures": default_count,
                "default_cap": cap_default,
                "scale_hub_seed_max": scale_max,
                "scale_seed_cap": cap_scale,
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())