#!/usr/bin/env python3
"""Emit a human-readable recall summary from pinned published_metrics JSON."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
BENCH_DIR = ROOT / "data" / "benchmarks"


def _repo_relative(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)
DEFAULT_METRICS = BENCH_DIR / "published_metrics.json"
DEFAULT_RECALL_MD = BENCH_DIR / "RECALL_REPORT.md"

TIER_SPECS: tuple[tuple[str, str, str], ...] = (
    ("default", "published_metrics.json", "baselines.json"),
    ("scale", "published_metrics_scale.json", "baselines_scale.json"),
    ("props_embedding", "published_metrics_props.json", "baselines_props.json"),
)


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


def _hybrid_block(payload: dict[str, Any]) -> object:
    hybrid_block = payload.get("fixtures_hybrid_embedding")
    if hybrid_block is None and isinstance(payload.get("all_fixtures_hybrid_embedding"), dict):
        hybrid_block = payload["all_fixtures_hybrid_embedding"].get("fixtures")
    return hybrid_block


def _load_floors(baselines_path: Path) -> dict[str, float]:
    if not baselines_path.is_file():
        return {}
    doc = json.loads(baselines_path.read_text(encoding="utf-8"))
    raw = doc.get("fixtures")
    if not isinstance(raw, dict):
        return {}
    return {str(fid): float(floor) for fid, floor in raw.items()}


def build_tier_report(metrics_path: Path, *, baselines_path: Path | None = None) -> dict[str, Any]:
    payload = json.loads(metrics_path.read_text(encoding="utf-8"))
    min_doc = float(payload.get("min_recall_at_gold", 0.66))
    floors = _load_floors(baselines_path) if baselines_path else {}
    fts_rows = _fixture_rows(payload.get("fixtures"))
    hybrid_rows = _fixture_rows(_hybrid_block(payload))
    fts_recalls = [r for _, r, _ in fts_rows]
    hybrid_recalls = [r for _, r, _ in hybrid_rows]
    min_fts = min(fts_recalls) if fts_recalls else None
    min_hybrid = min(hybrid_recalls) if hybrid_recalls else None
    below_floor: list[str] = []

    def _check(label: str, fid: str, recall: float) -> None:
        floor = floors.get(fid, min_doc)
        if recall < floor:
            below_floor.append(f"{label}:{fid}")

    for fid, recall, _ in fts_rows:
        _check("fts", fid, recall)
    for fid, recall, _ in hybrid_rows:
        _check("hybrid", fid, recall)

    return {
        "metrics_path": _repo_relative(metrics_path),
        "baselines_path": _repo_relative(baselines_path) if baselines_path else None,
        "tier": payload.get("tier") or metrics_path.stem.replace("published_metrics", "default").replace("_", ""),
        "fixture_count": len(fts_rows),
        "min_recall_at_gold_fts": min_fts,
        "min_recall_at_gold_hybrid": min_hybrid,
        "below_baseline_floor": below_floor,
        "fixtures_fts": [{"id": f, "recall_at_gold": r, "task": t} for f, r, t in fts_rows],
        "fixtures_hybrid": [{"id": f, "recall_at_gold": r, "task": t} for f, r, t in hybrid_rows],
        "embedding_provider": payload.get("embedding_provider"),
    }


def build_report(metrics_path: Path, *, baselines_path: Path | None = None) -> dict[str, Any]:
    """Single-file report (default tier); fields match pre–multi-tier JSON."""
    tier = build_tier_report(metrics_path, baselines_path=baselines_path)
    return {
        "metrics_path": tier["metrics_path"],
        "default_fixture_count": tier["fixture_count"],
        "min_recall_at_gold_fts": tier["min_recall_at_gold_fts"],
        "min_recall_at_gold_hybrid": tier["min_recall_at_gold_hybrid"],
        "below_baseline_floor": tier["below_baseline_floor"],
        "fixtures_fts": tier["fixtures_fts"],
        "fixtures_hybrid": tier["fixtures_hybrid"],
    }


def build_all_tiers_report(root: Path = ROOT) -> dict[str, Any]:
    tiers: dict[str, Any] = {}
    combined_below: list[str] = []
    for tier_name, metrics_name, baselines_name in TIER_SPECS:
        metrics_path = root / "data" / "benchmarks" / metrics_name
        baselines_path = root / "data" / "benchmarks" / baselines_name
        if not metrics_path.is_file():
            continue
        tier = build_tier_report(metrics_path, baselines_path=baselines_path)
        tier["tier"] = tier_name
        tiers[tier_name] = tier
        for item in tier["below_baseline_floor"]:
            combined_below.append(f"{tier_name}:{item}")
    default = tiers.get("default", {})
    return {
        "tiers": tiers,
        "below_baseline_floor": combined_below,
        "default_fixture_count": default.get("fixture_count", 0),
        "min_recall_at_gold_fts": default.get("min_recall_at_gold_fts"),
        "min_recall_at_gold_hybrid": default.get("min_recall_at_gold_hybrid"),
        "metrics_path": default.get("metrics_path"),
        "fixtures_fts": default.get("fixtures_fts", []),
        "fixtures_hybrid": default.get("fixtures_hybrid", []),
    }


def _markdown_tier(title: str, tier: dict[str, Any]) -> list[str]:
    lines = [
        f"## {title}",
        "",
        f"- **Metrics:** `{tier['metrics_path']}`",
        f"- **Fixtures:** {tier['fixture_count']}",
        f"- **Min recall (FTS):** {tier['min_recall_at_gold_fts']}",
        f"- **Min recall (hybrid):** {tier['min_recall_at_gold_hybrid']}",
    ]
    if tier.get("embedding_provider"):
        lines.append(f"- **Embedding provider:** `{tier['embedding_provider']}`")
    if tier["below_baseline_floor"]:
        lines.append(f"- **Below per-fixture floor:** {', '.join(tier['below_baseline_floor'])}")
    else:
        lines.append("- **Below per-fixture floor:** none")
    lines.extend(["", "### FTS + graph", ""])
    for row in tier["fixtures_fts"]:
        lines.append(f"- `{row['id']}` — **{row['recall_at_gold']}** — {row['task']}")
    if tier["fixtures_hybrid"]:
        lines.extend(["", "### Hybrid embedding", ""])
        for row in tier["fixtures_hybrid"]:
            lines.append(f"- `{row['id']}` — **{row['recall_at_gold']}** — {row['task']}")
    lines.append("")
    return lines


def markdown_report(report: dict[str, Any]) -> str:
    if "tiers" in report:
        lines = ["# ACG published recall report", ""]
        for tier_name in ("default", "scale", "props_embedding"):
            tier = report["tiers"].get(tier_name)
            if tier:
                title = {
                    "default": "Default tier (FTS + hybrid)",
                    "scale": "Scale tier",
                    "props_embedding": "Props embedding tier (BYO hybrid)",
                }[tier_name]
                lines.extend(_markdown_tier(title, tier))
        if report["below_baseline_floor"]:
            lines.extend(
                [
                    "## CI gate",
                    "",
                    f"- **Below baseline (any tier):** {', '.join(report['below_baseline_floor'])}",
                    "",
                ]
            )
        else:
            lines.extend(["## CI gate", "", "- **Below baseline (any tier):** none", ""])
        return "\n".join(lines)
    return _markdown_legacy(report)


def _markdown_legacy(report: dict) -> str:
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
        help=f"Write markdown here (implies --all-tiers); default pin: {DEFAULT_RECALL_MD.name}",
    )
    args = parser.parse_args()
    use_all = args.all_tiers or args.out is not None or args.metrics is None
    if use_all and args.metrics is None:
        report = build_all_tiers_report()
        report_root_key = True
    elif args.metrics is not None:
        baselines = BENCH_DIR / "baselines.json"
        report = build_report(args.metrics, baselines_path=baselines)
        report_root_key = False
    else:
        report = build_all_tiers_report()
        report_root_key = True

    if args.format == "json":
        print(json.dumps({"status": "ok", **report}, indent=2, sort_keys=True))
    else:
        text = markdown_report(report)
        out_path = args.out
        if out_path is None and report_root_key:
            out_path = DEFAULT_RECALL_MD
        if out_path is not None:
            out_path.write_text(text, encoding="utf-8")
        else:
            print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())