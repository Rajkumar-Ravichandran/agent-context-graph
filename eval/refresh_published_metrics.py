#!/usr/bin/env python3
"""Rewrite data/benchmarks/published_metrics.json from current acg bench output."""

from __future__ import annotations

import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from acg.bench import (  # noqa: E402
    run_all_fixtures_bench,
    run_all_fixtures_embedding_bench,
    run_sketch_bench,
)


def _slim(row: dict) -> dict:
    return {
        "gold_count": row["gold_count"],
        "node_count": row["node_count"],
        "recall_at_gold": row["recall_at_gold"],
        "task": row["task"],
        "use_embedding": row["use_embedding"],
    }


def main() -> int:
    all_fixtures = run_all_fixtures_bench()
    all_emb = run_all_fixtures_embedding_bench()
    sketch = run_sketch_bench()
    payload = {
        "schema_version": 2,
        "published_at": date.today().isoformat(),
        "min_recall_at_gold": all_fixtures["min_recall_at_gold"],
        "fixtures": {fid: _slim(m) for fid, m in all_fixtures["fixtures"].items()},
        "fixtures_hybrid_embedding": {
            fid: _slim(m) for fid, m in all_emb["fixtures"].items()
        },
        "sketch_with_embedding": _slim(sketch["with_embedding"]),
    }
    out = ROOT / "data" / "benchmarks" / "published_metrics.json"
    out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({"status": "ok", "out": str(out)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())