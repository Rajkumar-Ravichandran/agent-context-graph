#!/usr/bin/env python3
"""Compare recall across two acg bench JSON files (e.g. CI artifacts from different tags)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _fixtures_block(block: object) -> dict:
    if not isinstance(block, dict):
        return {}
    fixtures = block.get("fixtures")
    return fixtures if isinstance(fixtures, dict) else {}


def _default_fixtures(report: dict) -> dict:
    return _fixtures_block(report.get("all_fixtures"))


def _recall_drift(
    changes: dict[str, dict],
    base_fx: dict,
    cand_fx: dict,
    *,
    prefix: str = "",
) -> None:
    label = f"{prefix}:" if prefix else ""
    for fixture_id in sorted(set(base_fx) | set(cand_fx)):
        b = base_fx.get(fixture_id, {}).get("recall_at_gold")
        c = cand_fx.get(fixture_id, {}).get("recall_at_gold")
        if b != c:
            key = f"{label}{fixture_id}" if label else fixture_id
            changes[key] = {"baseline": b, "candidate": c}


def diff(baseline: dict, candidate: dict) -> dict[str, dict]:
    changes: dict[str, dict] = {}
    _recall_drift(
        changes,
        _default_fixtures(baseline),
        _default_fixtures(candidate),
    )
    hybrid_b = _fixtures_block(baseline.get("all_fixtures_hybrid_embedding"))
    hybrid_c = _fixtures_block(candidate.get("all_fixtures_hybrid_embedding"))
    _recall_drift(changes, hybrid_b, hybrid_c, prefix="hybrid")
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