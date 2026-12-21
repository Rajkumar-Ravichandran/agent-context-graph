#!/usr/bin/env python3
"""Stdout portable discover JSON for TraceBench acg-discover-import."""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

# Allow running from repo root without install
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from acg.discover_export import summary_from_sketch_db  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", type=Path, default=None)
    parser.add_argument(
        "--portfolio",
        action="store_true",
        help="emit multi-fixture discover summary (all profiles)",
    )
    args = parser.parse_args()
    db = args.db or Path(tempfile.mkdtemp()) / "acg-discover.db"
    if args.portfolio:
        from acg.discover_export import summary_from_portfolio_db

        summary = summary_from_portfolio_db(db)
    else:
        summary = summary_from_sketch_db(db)
    json.dump(summary, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())