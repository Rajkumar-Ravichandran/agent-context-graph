#!/usr/bin/env python3
"""CI gate: pinned recall report matches generator and respects baseline floors."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from acg.recall_report import (  # noqa: E402
    build_all_tiers_report,
    default_recall_md_path,
    markdown_report,
)


def main() -> int:
    report = build_all_tiers_report(ROOT)
    errors: list[str] = []
    md_path = default_recall_md_path(ROOT)
    if report["below_baseline_floor"]:
        errors.append(f"fixtures below baseline: {report['below_baseline_floor']}")
    if not md_path.is_file():
        errors.append(f"missing pinned report: {md_path.relative_to(ROOT)}")
    else:
        expected = markdown_report(report)
        actual = md_path.read_text(encoding="utf-8")
        if actual != expected:
            errors.append(
                "RECALL_REPORT.md stale (run: acg recall-report --format markdown "
                "or python eval/publish_recall_report.py --format markdown)"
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