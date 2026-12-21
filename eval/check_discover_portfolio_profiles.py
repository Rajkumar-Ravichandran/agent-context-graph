#!/usr/bin/env python3
"""Golden portfolio summary must match discover profile manifest (counts + fixture ids)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from acg.bench import iter_manifest_fixtures, load_manifest  # noqa: E402
from acg.discover_profiles import fixture_for_profile, load_discover_profiles  # noqa: E402

GOLDEN = ROOT / "examples" / "discover" / "summary-portfolio.json"
TASKS_PER_PROFILE = 3  # fts + embedding + need_graph


def main() -> int:
    if not GOLDEN.is_file():
        print(json.dumps({"status": "error", "error": f"missing {GOLDEN}"}), file=sys.stderr)
        return 2
    golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
    profiles_doc = load_discover_profiles()
    profiles = profiles_doc["profiles"]
    manifest = load_manifest()
    scale_ids = {
        f["id"]
        for f in iter_manifest_fixtures(manifest, include_scale=True)
        if f.get("tier") == "scale"
    }
    errors: list[str] = []
    seen_portfolio_ns: dict[str, str] = {}

    expected_tasks = len(profiles) * TASKS_PER_PROFILE
    total = golden.get("summary", {}).get("total_tasks")
    if total != expected_tasks:
        errors.append(f"summary.total_tasks {total!r} != {expected_tasks} ({len(profiles)} profiles)")

    graphs = golden.get("fixture_need_graphs")
    if not isinstance(graphs, list):
        errors.append("fixture_need_graphs must be array")
    else:
        if len(graphs) != len(profiles):
            errors.append(f"fixture_need_graphs length {len(graphs)} != profiles {len(profiles)}")
        graph_ids = [g.get("fixture_id") for g in graphs if isinstance(g, dict)]
        profile_ids = [p["fixture_id"] for p in profiles]
        if graph_ids != profile_ids:
            errors.append(f"fixture_need_graphs fixture_id order {graph_ids!r} != profiles {profile_ids!r}")

    tasks = golden.get("task_results")
    if isinstance(tasks, list):
        names = {t.get("task_name") for t in tasks if isinstance(t, dict)}
        for profile in profiles:
            fid = profile["fixture_id"]
            legacy = profile.get("legacy_task_prefix")
            if legacy:
                expected = {
                    "sketch_context_recall_fts",
                    "sketch_context_recall_embedding",
                    "need_graph_required_evidence",
                }
            else:
                expected = {
                    f"{fid}:context_recall_fts",
                    f"{fid}:context_recall_embedding",
                    f"{fid}:need_graph_evidence",
                }
            missing = expected - names
            if missing:
                errors.append(f"profile {fid!r} missing task_results: {sorted(missing)}")

    for profile in profiles:
        fid = profile["fixture_id"]
        fixture = fixture_for_profile(manifest, fid)
        pns = profile.get("portfolio_namespace")
        if fid in scale_ids:
            if not isinstance(pns, str) or not pns.strip():
                errors.append(f"scale profile {fid!r} requires portfolio_namespace")
        if isinstance(pns, str) and pns.strip():
            if pns == fixture["namespace"] and fid in scale_ids:
                errors.append(
                    f"scale profile {fid!r} portfolio_namespace must differ from bench namespace {pns!r}"
                )
            prior = seen_portfolio_ns.get(pns)
            if prior and prior != fid:
                errors.append(f"duplicate portfolio_namespace {pns!r} on {prior!r} and {fid!r}")
            seen_portfolio_ns[pns] = fid

    if errors:
        print(json.dumps({"status": "error", "errors": errors}, indent=2), file=sys.stderr)
        return 1
    print(
        json.dumps(
            {
                "status": "ok",
                "profiles": len(profiles),
                "total_tasks": expected_tasks,
                "path": str(GOLDEN),
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())