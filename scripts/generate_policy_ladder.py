#!/usr/bin/env python3
"""Write a deterministic policy-ladder bench JSONL from a registered preset or spec fields."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from acg.policy_ladder import policy_ladder_presets, render_jsonl  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    presets = policy_ladder_presets(ROOT)
    parser.add_argument("--preset", choices=sorted(presets.keys()), default=None)
    parser.add_argument("--fixture-id", required=False)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if not args.preset:
        parser.error("--preset is required (fixtures must match 11-node policy ladder template)")
    spec = presets[args.preset]
    if args.fixture_id and args.fixture_id != spec.fixture_id:
        parser.error(f"--fixture-id {args.fixture_id!r} != preset {spec.fixture_id!r}")
    text = render_jsonl(spec)
    args.out.write_text(text, encoding="utf-8")
    print(
        json.dumps(
            {
                "status": "ok",
                "preset": args.preset,
                "fixture_id": spec.fixture_id,
                "namespace": spec.namespace,
                "out": str(args.out.resolve()),
                "lines": text.count("\n"),
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())