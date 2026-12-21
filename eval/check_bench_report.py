#!/usr/bin/env python3
"""Validate acg bench JSON (e.g. CI artifact) against published_metrics.json."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METRICS = ROOT / "data" / "benchmarks" / "published_metrics.json"
METRICS_SCALE = ROOT / "data" / "benchmarks" / "published_metrics_scale.json"
METRICS_PROPS = ROOT / "data" / "benchmarks" / "published_metrics_props.json"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _check_fixture_recalls(
    block: dict,
    expected: dict,
    *,
    label: str,
) -> list[str]:
    errors: list[str] = []
    for fixture_id, exp in expected.items():
        if fixture_id not in block:
            errors.append(f"report missing fixture {fixture_id!r}")
            continue
        live = block[fixture_id]
        if live.get("recall_at_gold") != exp.get("recall_at_gold"):
            errors.append(
                f"{label}{fixture_id}: recall {live.get('recall_at_gold')} "
                f"!= published {exp.get('recall_at_gold')}"
            )
    return errors


def check(
    report: dict,
    published: dict,
    *,
    scale_published: dict | None = None,
    props_published: dict | None = None,
    fts_only: bool = False,
) -> list[str]:
    errors: list[str] = []
    block = report.get("all_fixtures", {}).get("fixtures")
    if not isinstance(block, dict):
        errors.append("report missing all_fixtures.fixtures object")
        return errors
    errors.extend(
        _check_fixture_recalls(block, published.get("fixtures", {}), label="")
    )
    if scale_published:
        errors.extend(
            _check_fixture_recalls(
                block,
                scale_published.get("fixtures", {}),
                label="scale:",
            )
        )
    hybrid_block = report.get("all_fixtures_hybrid_embedding", {}).get("fixtures")
    hybrid_expected = published.get("fixtures_hybrid_embedding")
    if hybrid_expected and not fts_only:
        if not isinstance(hybrid_block, dict):
            errors.append("report missing all_fixtures_hybrid_embedding.fixtures object")
        else:
            errors.extend(
                _check_fixture_recalls(
                    hybrid_block,
                    hybrid_expected,
                    label="hybrid:",
                )
            )
    if (
        scale_published
        and not fts_only
        and hybrid_block is not None
        and isinstance(hybrid_block, dict)
    ):
        scale_hybrid = scale_published.get("fixtures_hybrid_embedding")
        if scale_hybrid:
            errors.extend(
                _check_fixture_recalls(
                    hybrid_block,
                    scale_hybrid,
                    label="scale-hybrid:",
                )
            )
    if props_published:
        errors.extend(
            _check_fixture_recalls(
                block,
                props_published.get("fixtures", {}),
                label="props:",
            )
        )
        if not fts_only and isinstance(hybrid_block, dict):
            errors.extend(
                _check_fixture_recalls(
                    hybrid_block,
                    props_published.get("fixtures_hybrid_embedding", {}),
                    label="props-hybrid:",
                )
            )
    sketch_emb = report.get("with_embedding")
    pub_emb = published.get("sketch_with_embedding")
    if not fts_only and isinstance(sketch_emb, dict) and isinstance(pub_emb, dict):
        if sketch_emb.get("recall_at_gold") != pub_emb.get("recall_at_gold"):
            errors.append("sketch with_embedding recall drift vs published_metrics")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="acg bench JSON output")
    parser.add_argument(
        "--include-scale",
        action="store_true",
        help="also compare scale-tier fixtures to published_metrics_scale.json",
    )
    parser.add_argument(
        "--fts-only",
        action="store_true",
        help="only check FTS recalls (reports from acg bench --fts-only)",
    )
    parser.add_argument(
        "--include-props-embedding",
        action="store_true",
        help="also compare props_embedding tier to published_metrics_props.json",
    )
    args = parser.parse_args()
    if not METRICS.is_file():
        print(json.dumps({"status": "error", "error": "missing published_metrics.json"}), file=sys.stderr)
        return 2
    if not args.report.is_file():
        print(json.dumps({"status": "error", "error": f"missing {args.report}"}), file=sys.stderr)
        return 2
    report = _load(args.report)
    published = _load(METRICS)
    scale_published = None
    if args.include_scale:
        if not METRICS_SCALE.is_file():
            print(
                json.dumps({"status": "error", "error": "missing published_metrics_scale.json"}),
                file=sys.stderr,
            )
            return 2
        scale_published = _load(METRICS_SCALE)
    props_published = None
    if args.include_props_embedding:
        if not METRICS_PROPS.is_file():
            print(
                json.dumps({"status": "error", "error": "missing published_metrics_props.json"}),
                file=sys.stderr,
            )
            return 2
        props_published = _load(METRICS_PROPS)
    errors = check(
        report,
        published,
        scale_published=scale_published,
        props_published=props_published,
        fts_only=args.fts_only,
    )
    if errors:
        print(json.dumps({"status": "error", "errors": errors}, indent=2), file=sys.stderr)
        return 1
    checked = len(published.get("fixtures", {}))
    if not args.fts_only:
        checked += len(published.get("fixtures_hybrid_embedding", {}))
    if scale_published:
        checked += len(scale_published.get("fixtures", {}))
        checked += len(scale_published.get("fixtures_hybrid_embedding", {}))
    if props_published:
        checked += len(props_published.get("fixtures", {}))
        if not args.fts_only:
            checked += len(props_published.get("fixtures_hybrid_embedding", {}))
    print(json.dumps({"status": "ok", "fixtures_checked": checked}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())