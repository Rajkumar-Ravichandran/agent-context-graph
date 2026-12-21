#!/usr/bin/env python3
"""Compare recall across two acg bench JSON files (e.g. CI artifacts from different tags)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _fixtures(report: dict) -> dict:
    block = report.get("all_fixtures", {}).get("fixtures")
    return block if isinstance(block, dict) else {}


def diff(baseline: dict, candidate: dict) -> dict[str, dict]:
    base_fx = _fixtures(baseline)
    cand_fx = _fixtures(candidate)
    changes: dict[str, dict] = {}
    for fixture_id in sorted(set(base_fx) | set(cand_fx)):
        b = base_fx.get(fixture_id, {}).get("recall_at_gold")
        c = cand_fx.get(fixture_id, {}).get("recall_at_gold")
        if b != c:
            changes[fixture_id] = {"baseline": b, "candidate": c}
    hybrid_b = _fixtures(baseline.get("all_fixtures_hybrid_embedding", {}))
    hybrid_c = _fixtures(candidate.get("all_fixtures_hybrid_embedding", {}))
    for fixture_id in sorted(set(hybrid_b) | set(hybrid_c)):
        b = hybrid_b.get(fixture_id, {}).get("recall_at_gold")
        c = hybrid_c.get(fixture_id, {}).get("recall_at_gold")
        if b != c:
            changes[f"hybrid:{fixture_id}"] = {"baseline": b, "candidate": c}
    sketch_b = baseline.get("with_embedding", {}).get("recall_at_gold")
    sketch_c = candidate.get("with_embedding", {}).get("recall_at_gold")
    if sketch_b != sketch_c:
        changes["__sketch_with_embedding__"] = {"baseline": sketch_b, "candidate": sketch_c}
    return changes


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument(
        "--fail-on-drift",
        action="store_true",
        help="exit 1 when any recall differs",
    )
    args = parser.parse_args()
    baseline = json.loads(args.baseline.read_text(encoding="utf-8"))
    candidate = json.loads(args.candidate.read_text(encoding="utf-8"))
    changes = diff(baseline, candidate)
    payload = {"status": "ok" if not changes else "drift", "changes": changes}
    print(json.dumps(payload, indent=2, sort_keys=True))
    if changes and args.fail_on_drift:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())