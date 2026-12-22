#!/usr/bin/env python3
"""Emit a human-readable recall summary from pinned published_metrics JSON."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_METRICS = ROOT / "data" / "benchmarks" / "published_metrics.json"


def _fixture_rows(fixtures: object) -> list[tuple[str, float, str]]:
    if not isinstance(fixtures, dict):
        return []
    out: list[tuple[str, float, str]] = []
    for fid, row in sorted(fixtures.items()):
        if not isinstance(row, dict):
            continue
        recall = float(row.get("recall_at_gold", 0.0))
        task = str(row.get("task", ""))
        out.append((fid, recall, task))
    return out


def build_report(metrics_path: Path) -> dict:
    payload = json.loads(metrics_path.read_text(encoding="utf-8"))
    fts_rows = _fixture_rows(payload.get("fixtures"))
    hybrid_block = payload.get("fixtures_hybrid_embedding")
    if hybrid_block is None and isinstance(payload.get("all_fixtures_hybrid_embedding"), dict):
        hybrid_block = payload["all_fixtures_hybrid_embedding"].get("fixtures")
    hybrid_rows = _fixture_rows(hybrid_block)
    fts_recalls = [r for _, r, _ in fts_rows]
    hybrid_recalls = [r for _, r, _ in hybrid_rows]
    min_fts = min(fts_recalls) if fts_recalls else None
    min_hybrid = min(hybrid_recalls) if hybrid_recalls else None
    below_floor: list[str] = []
    floor = 0.66
    for fid, recall, _ in fts_rows:
        if recall < floor:
            below_floor.append(f"fts:{fid}")
    for fid, recall, _ in hybrid_rows:
        if recall < floor:
            below_floor.append(f"hybrid:{fid}")
    return {
        "metrics_path": str(metrics_path),
        "default_fixture_count": len(fts_rows),
        "min_recall_at_gold_fts": min_fts,
        "min_recall_at_gold_hybrid": min_hybrid,
        "below_baseline_floor": below_floor,
        "fixtures_fts": [{"id": f, "recall_at_gold": r, "task": t} for f, r, t in fts_rows],
        "fixtures_hybrid": [{"id": f, "recall_at_gold": r, "task": t} for f, r, t in hybrid_rows],
    }


def _markdown(report: dict) -> str:
    lines = [
        "# ACG published recall report",
        "",
        f"- **Metrics file:** `{report['metrics_path']}`",
        f"- **Default fixtures:** {report['default_fixture_count']}",
        f"- **Min recall (FTS):** {report['min_recall_at_gold_fts']}",
        f"- **Min recall (hybrid):** {report['min_recall_at_gold_hybrid']}",
    ]
    if report["below_baseline_floor"]:
        lines.append(f"- **Below floor (0.66):** {', '.join(report['below_baseline_floor'])}")
    else:
        lines.append("- **Below floor (0.66):** none")
    lines.extend(["", "## FTS + graph", ""])
    for row in report["fixtures_fts"]:
        lines.append(f"- `{row['id']}` — **{row['recall_at_gold']}** — {row['task']}")
    lines.extend(["", "## Hybrid embedding", ""])
    for row in report["fixtures_hybrid"]:
        lines.append(f"- `{row['id']}` — **{row['recall_at_gold']}** — {row['task']}")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--metrics", type=Path, default=DEFAULT_METRICS)
    parser.add_argument("--format", choices=("json", "markdown"), default="markdown")
    args = parser.parse_args()
    if not args.metrics.is_file():
        print(json.dumps({"status": "error", "error": f"missing {args.metrics}"}), file=sys.stderr)
        return 2
    report = build_report(args.metrics)
    if args.format == "json":
        print(json.dumps({"status": "ok", **report}, indent=2, sort_keys=True))
    else:
        print(_markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())