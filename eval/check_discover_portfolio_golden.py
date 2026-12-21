#!/usr/bin/env python3
"""Fail if examples/discover/summary-portfolio.json is stale vs discover profiles."""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from acg.discover_export import summary_from_portfolio_db  # noqa: E402

GOLDEN = ROOT / "examples" / "discover" / "summary-portfolio.json"
RUN_ID = "acg-portfolio-v1"


def main() -> int:
    live = summary_from_portfolio_db(Path(tempfile.mkdtemp()) / "check.db", run_id=RUN_ID)
    if not GOLDEN.is_file():
        print(json.dumps({"status": "error", "error": f"missing {GOLDEN}"}), file=sys.stderr)
        return 2
    golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
    if live == golden:
        if not live.get("acg_verified"):
            print(
                json.dumps({"status": "error", "error": "live portfolio export acg_verified is false"}),
                file=sys.stderr,
            )
            return 1
        if live.get("summary", {}).get("failed_tasks", 1) != 0:
            print(
                json.dumps({"status": "error", "error": "live portfolio export has failed_tasks"}),
                file=sys.stderr,
            )
            return 1
        print(json.dumps({"status": "ok", "path": str(GOLDEN), "tasks": live["summary"]["total_tasks"]}))
        return 0
    print(
        json.dumps(
            {
                "status": "error",
                "error": "summary-portfolio.json is stale",
                "hint": "regenerate: python -c \"...\" or pytest tests/test_discover_portfolio.py after fix",
                "live_tasks": live["summary"]["total_tasks"],
                "golden_tasks": golden.get("summary", {}).get("total_tasks"),
            },
            indent=2,
        ),
        file=sys.stderr,
    )
    print(
        "Regenerate:\n"
        "  .venv/bin/python - <<'PY'\n"
        "import json, tempfile\n"
        "from pathlib import Path\n"
        "from acg.discover_export import summary_from_portfolio_db\n"
        f"p = summary_from_portfolio_db(Path(tempfile.mkdtemp())/'p.db', run_id='{RUN_ID}')\n"
        f"Path('{GOLDEN.relative_to(ROOT)}').write_text(json.dumps(p, indent=2, sort_keys=True)+'\\n')\n"
        "PY",
        file=sys.stderr,
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())