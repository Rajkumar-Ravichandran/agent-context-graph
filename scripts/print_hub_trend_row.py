#!/usr/bin/env python3
"""Print one JSONL line for github-portfolio/TREND_LEDGER.jsonl (manual append)."""

from __future__ import annotations

import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _version() -> str:
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    match = re.search(r'^version\s*=\s*"([^"]+)"', text, re.MULTILINE)
    return match.group(1) if match else "unknown"


def main() -> int:
    twist = " ".join(sys.argv[1:]) or "milestone release"
    row = {
        "date": date.today().isoformat(),
        "repo": "Rajkumar-Ravichandran/agent-context-graph",
        "stars_approx": None,
        "signal": f"v{_version()} portfolio eval spine",
        "decision": "ship",
        "twist": twist,
        "artifact": (
            f"https://github.com/Rajkumar-Ravichandran/agent-context-graph/releases/tag/v{_version()}"
        ),
    }
    print(json.dumps(row, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())