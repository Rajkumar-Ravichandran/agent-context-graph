#!/usr/bin/env python3
"""Rewrite published metrics JSON from current acg bench output."""

from __future__ import annotations

import argparse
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


def _write_payload(path: Path, payload: dict[str, object]) -> None:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--include-scale",
        action="store_true",
        help="also refresh data/benchmarks/published_metrics_scale.json",
    )
    args = parser.parse_args()

    all_fixtures = run_all_fixtures_bench(include_scale=False)
    all_emb = run_all_fixtures_embedding_bench(include_scale=False)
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
    _write_payload(out, payload)
    written = [str(out)]

    if args.include_scale:
        scale_ft = run_all_fixtures_bench(include_scale=True)
        scale_emb = run_all_fixtures_embedding_bench(include_scale=True)
        scale_ids = {"synthetic-hub-60", "synthetic-hub-100"}
        scale_payload = {
            "schema_version": 1,
            "published_at": date.today().isoformat(),
            "min_recall_at_gold": scale_ft["min_recall_at_gold"],
            "tier": "scale",
            "fixtures": {
                fid: _slim(m)
                for fid, m in scale_ft["fixtures"].items()
                if fid in scale_ids
            },
            "fixtures_hybrid_embedding": {
                fid: _slim(m)
                for fid, m in scale_emb["fixtures"].items()
                if fid in scale_ids
            },
        }
        scale_out = ROOT / "data" / "benchmarks" / "published_metrics_scale.json"
        _write_payload(scale_out, scale_payload)
        written.append(str(scale_out))

    print(json.dumps({"status": "ok", "written": written}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())