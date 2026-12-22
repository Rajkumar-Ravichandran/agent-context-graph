#!/usr/bin/env python3
"""CI gate: pinned recall report matches generator and respects baseline floors."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "eval"))

from publish_recall_report import (  # noqa: E402
    DEFAULT_RECALL_MD,
    build_all_tiers_report,
    markdown_report,
)


def main() -> int:
    report = build_all_tiers_report()
    errors: list[str] = []
    if report["below_baseline_floor"]:
        errors.append(f"fixtures below baseline: {report['below_baseline_floor']}")
    if not DEFAULT_RECALL_MD.is_file():
        errors.append(f"missing pinned report: {DEFAULT_RECALL_MD.relative_to(ROOT)}")
    else:
        expected = markdown_report(report)
        actual = DEFAULT_RECALL_MD.read_text(encoding="utf-8")
        if actual != expected:
            errors.append(
                f"{DEFAULT_RECALL_MD.name} stale (run: python eval/publish_recall_report.py --format markdown)"
            )
    if errors:
        print(json.dumps({"status": "error", "errors": errors}), file=sys.stderr)
        return 1
    print(
        json.dumps(
            {
                "status": "ok",
                "tiers": sorted(report["tiers"]),
                "default_fixtures": report["default_fixture_count"],
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())