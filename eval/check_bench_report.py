#!/usr/bin/env python3
"""Validate acg bench JSON (e.g. CI artifact) against published_metrics.json."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METRICS = ROOT / "data" / "benchmarks" / "published_metrics.json"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def check(report: dict, published: dict) -> list[str]:
    errors: list[str] = []
    block = report.get("all_fixtures", {}).get("fixtures")
    if not isinstance(block, dict):
        errors.append("report missing all_fixtures.fixtures object")
        return errors
    expected = published.get("fixtures", {})
    for fixture_id, exp in expected.items():
        if fixture_id not in block:
            errors.append(f"report missing fixture {fixture_id!r}")
            continue
        live = block[fixture_id]
        if live.get("recall_at_gold") != exp.get("recall_at_gold"):
            errors.append(
                f"{fixture_id}: recall {live.get('recall_at_gold')} != published {exp.get('recall_at_gold')}"
            )
    sketch_emb = report.get("with_embedding")
    pub_emb = published.get("sketch_with_embedding")
    if isinstance(sketch_emb, dict) and isinstance(pub_emb, dict):
        if sketch_emb.get("recall_at_gold") != pub_emb.get("recall_at_gold"):
            errors.append("sketch with_embedding recall drift vs published_metrics")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="acg bench JSON output")
    args = parser.parse_args()
    if not METRICS.is_file():
        print(json.dumps({"status": "error", "error": "missing published_metrics.json"}), file=sys.stderr)
        return 2
    if not args.report.is_file():
        print(json.dumps({"status": "error", "error": f"missing {args.report}"}), file=sys.stderr)
        return 2
    report = _load(args.report)
    published = _load(METRICS)
    errors = check(report, published)
    if errors:
        print(json.dumps({"status": "error", "errors": errors}, indent=2), file=sys.stderr)
        return 1
    print(json.dumps({"status": "ok", "fixtures_checked": len(published.get("fixtures", {}))}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())