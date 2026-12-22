#!/usr/bin/env python3
"""Emit a human-readable recall summary from pinned published_metrics JSON."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from acg.recall_report import format_report, resolve_report  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--metrics", type=Path, default=None, help="Single metrics file (legacy)")
    parser.add_argument(
        "--all-tiers",
        action="store_true",
        help="Roll up default + scale + props published_metrics (default for markdown out-file)",
    )
    parser.add_argument("--format", choices=("json", "markdown"), default="markdown")
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Write markdown here (implies --all-tiers); default pin: RECALL_REPORT.md",
    )
    args = parser.parse_args()
    report, use_default_out = resolve_report(
        root=ROOT,
        metrics=args.metrics,
        all_tiers=args.all_tiers,
        out=args.out,
    )
    body = format_report(
        report,
        fmt=args.format,
        out=args.out,
        use_default_out=use_default_out and args.format == "markdown",
        root=ROOT,
    )
    if body is not None:
        print(body)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())