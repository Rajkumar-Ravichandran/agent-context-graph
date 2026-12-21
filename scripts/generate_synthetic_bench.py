#!/usr/bin/env python3
"""Write a deterministic synthetic bench JSONL fixture (+ optional manifest snippet)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from acg.synthetic_bench import (  # noqa: E402
    PRESETS,
    SyntheticBenchSpec,
    generate_rows,
    manifest_snippet,
    render_jsonl,
)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preset", choices=sorted(PRESETS.keys()), default=None)
    parser.add_argument("--fixture-id", default="synthetic-hub-40")
    parser.add_argument("--namespace", default="synth")
    parser.add_argument("--seed", type=int, default=40)
    parser.add_argument("--distractor-entities", type=int, default=30)
    parser.add_argument("--distractor-knowledge", type=int, default=5)
    parser.add_argument("--tier", default="default", choices=("default", "scale"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--print-manifest", action="store_true")
    args = parser.parse_args()

    if args.preset:
        spec = PRESETS[args.preset]
    else:
        spec = SyntheticBenchSpec(
            fixture_id=args.fixture_id,
            namespace=args.namespace,
            seed=args.seed,
            distractor_entities=args.distractor_entities,
            distractor_knowledge=args.distractor_knowledge,
        )
    rel = args.out
    if not rel.is_absolute():
        rel = ROOT / rel
    rel.parent.mkdir(parents=True, exist_ok=True)
    rows = generate_rows(spec)
    rel.write_text(render_jsonl(rows), encoding="utf-8")
    payload = {
        "status": "ok",
        "out": str(rel),
        "node_count": spec.node_count,
        "edge_count": sum(1 for r in rows if r.get("record_type") == "edge"),
    }
    if args.print_manifest:
        snippet = manifest_snippet(
            spec,
            path=str(rel.relative_to(ROOT)),
            tier=args.tier,
        )
        payload["manifest_fixture"] = snippet
        print(json.dumps(snippet, indent=2, sort_keys=True))
    print(json.dumps(payload, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())