#!/usr/bin/env python3
"""Stdout JSON summary for portfolio hub / KGA-style discover rows (ACG smoke)."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def _run_acg(repo: Path, db: Path) -> dict[str, object]:
    sketch = repo / "examples" / "sketch" / "nodes.jsonl"
    subprocess.run(["acg", "init", str(db)], check=True, cwd=repo)
    ingest = subprocess.run(
        [
            "acg",
            "ingest",
            "--db",
            str(db),
            "--namespace",
            "demo",
            "--strict-edges",
            str(sketch),
        ],
        capture_output=True,
        text=True,
        check=True,
        cwd=repo,
    )
    ingest_json = json.loads(ingest.stdout)
    ctx = subprocess.run(
        [
            "acg",
            "context",
            "--db",
            str(db),
            "--namespace",
            "demo",
            "--task",
            "payments auth",
            "--depth",
            "2",
        ],
        capture_output=True,
        text=True,
        check=True,
        cwd=repo,
    )
    ctx_json = json.loads(ctx.stdout)
    node_ids = [row["node"]["id"] for row in ctx_json.get("nodes", [])]
    return {
        "benchmark_id": "acg-agent-context-v1",
        "ingest": ingest_json,
        "context_node_count": len(node_ids),
        "context_top_ids": node_ids[:6],
        "acg_verified": True,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", default="acg-local-smoke")
    parser.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--db", type=Path, default=Path("/tmp/acg-portfolio-smoke.db"))
    args = parser.parse_args()
    summary = _run_acg(args.repo, args.db)
    out = {
        "run_id": args.run_id,
        "model_name": "acg-smoke",
        "acg_verified": summary["acg_verified"],
        "summary": {
            "benchmark_id": summary["benchmark_id"],
            "context_node_count": summary["context_node_count"],
        },
        "task_results": [
            {
                "task_name": "sketch_ingest_strict",
                "success": summary["ingest"].get("status") == "ok",
                "category_id": "agent-context-graph",
            },
            {
                "task_name": "sketch_context_hybrid",
                "success": summary["context_node_count"] >= 3,
                "category_id": "agent-context-graph",
            },
        ],
    }
    json.dump(out, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())