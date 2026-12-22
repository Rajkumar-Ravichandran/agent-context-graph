#!/usr/bin/env python3
"""Wheel parity: src/acg/published_benchmarks mirrors data/benchmarks pins."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "benchmarks"
DST = ROOT / "src" / "acg" / "published_benchmarks"
NAMES = (
    "published_metrics.json",
    "published_metrics_scale.json",
    "published_metrics_props.json",
    "baselines.json",
    "baselines_scale.json",
    "baselines_props.json",
    "RECALL_REPORT.md",
)


def main() -> int:
    errors: list[str] = []
    if not DST.is_dir():
        errors.append(f"missing {DST.relative_to(ROOT)}")
    else:
        for name in NAMES:
            src, dst = SRC / name, DST / name
            if not dst.is_file():
                errors.append(f"missing packaged {name}")
                continue
            if not src.is_file():
                errors.append(f"missing source {name}")
                continue
            if name.endswith(".json"):
                if json.loads(src.read_text()) != json.loads(dst.read_text()):
                    errors.append(f"stale packaged {name} (sync from data/benchmarks)")
            elif src.read_text(encoding="utf-8") != dst.read_text(encoding="utf-8"):
                errors.append(f"stale packaged {name}")
    if errors:
        print(json.dumps({"status": "error", "errors": errors}), file=sys.stderr)
        return 1
    print(json.dumps({"status": "ok", "files_checked": len(NAMES)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())