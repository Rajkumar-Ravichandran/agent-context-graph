#!/usr/bin/env python3
"""Golden portfolio summary must match discover profile manifest (counts + fixture ids)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from acg.bench import (  # noqa: E402
    fixture_jsonl_path,
    iter_manifest_fixtures,
    load_manifest,
    node_ids_in_fixture_jsonl,
)
from acg.discover_profiles import fixture_for_profile, load_discover_profiles  # noqa: E402

GOLDEN = ROOT / "examples" / "discover" / "summary-portfolio.json"
METRICS = ROOT / "data" / "benchmarks" / "published_metrics.json"
METRICS_SCALE = ROOT / "data" / "benchmarks" / "published_metrics_scale.json"
METRICS_PROPS = ROOT / "data" / "benchmarks" / "published_metrics_props.json"
TASKS_PER_PROFILE = 3  # fts + embedding + need_graph


def _published_doc(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _published_fixture_ids(path: Path) -> set[str]:
    fixtures = _published_doc(path).get("fixtures")
    if not isinstance(fixtures, dict):
        raise ValueError(f"{path}: fixtures must be object")
    return set(fixtures)


def _published_hybrid_ids(path: Path) -> set[str]:
    hybrids = _published_doc(path).get("fixtures_hybrid_embedding")
    if not isinstance(hybrids, dict):
        raise ValueError(f"{path}: fixtures_hybrid_embedding must be object")
    return set(hybrids)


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
    props_ids = {
        f["id"]
        for f in iter_manifest_fixtures(manifest, include_props_embedding=True)
        if f.get("tier") == "props_embedding"
    }
    default_ids = {f["id"] for f in iter_manifest_fixtures(manifest, include_scale=False)}
    published_default = _published_fixture_ids(METRICS)
    published_scale = _published_fixture_ids(METRICS_SCALE)
    published_props = _published_fixture_ids(METRICS_PROPS)
    hybrid_default = _published_hybrid_ids(METRICS)
    hybrid_scale = _published_hybrid_ids(METRICS_SCALE)
    hybrid_props = _published_hybrid_ids(METRICS_PROPS)
    errors: list[str] = []
    if not golden.get("acg_verified"):
        errors.append("golden acg_verified must be true")
    if golden.get("summary", {}).get("failed_tasks", 1) != 0:
        errors.append("golden summary.failed_tasks must be 0")
    seen_portfolio_ns: dict[str, str] = {}
    all_manifest_ids = {
        f["id"]
        for f in iter_manifest_fixtures(manifest, include_scale=True, include_props_embedding=True)
    }
    profile_id_set = {p["fixture_id"] for p in profiles}
    if profile_id_set != all_manifest_ids:
        missing = sorted(all_manifest_ids - profile_id_set)
        extra = sorted(profile_id_set - all_manifest_ids)
        errors.append(
            "discover profiles must equal manifest fixture ids; "
            f"missing={missing!r} extra={extra!r}"
        )

    profile_mr = profiles_doc.get("min_recall_at_gold")
    if profile_mr is not None:
        for path in (METRICS, METRICS_SCALE, METRICS_PROPS):
            pub_mr = _published_doc(path).get("min_recall_at_gold")
            if pub_mr != profile_mr:
                errors.append(
                    f"{path.name} min_recall_at_gold {pub_mr!r} != discover profiles {profile_mr!r}"
                )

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
        graphs_by_id = {
            g["fixture_id"]: g
            for g in graphs
            if isinstance(g, dict) and isinstance(g.get("fixture_id"), str)
        }
        for profile in profiles:
            fid = profile["fixture_id"]
            need = profile.get("need_graph")
            gsum = graphs_by_id.get(fid)
            if not isinstance(need, dict) or not isinstance(gsum, dict):
                continue
            if gsum.get("case_id") != need.get("case_id"):
                errors.append(
                    f"golden fixture_need_graphs case_id for {fid!r} "
                    f"{gsum.get('case_id')!r} != profile {need.get('case_id')!r}"
                )
            ev_g = sorted(gsum.get("required_evidence") or [])
            ev_p = sorted(need.get("required_evidence") or [])
            if ev_g != ev_p:
                errors.append(
                    f"golden required_evidence for {fid!r} {ev_g!r} != profile {ev_p!r}"
                )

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

    for profile in profiles:
        fid = profile["fixture_id"]
        fixture = fixture_for_profile(manifest, fid)
        if fid in scale_ids:
            if fid not in published_scale:
                errors.append(f"scale profile {fid!r} missing from published_metrics_scale.json")
            if fid not in hybrid_scale:
                errors.append(f"scale profile {fid!r} missing from published_metrics_scale hybrids")
        elif fid in props_ids:
            if not profile.get("portfolio_namespace"):
                errors.append(f"props profile {fid!r} requires portfolio_namespace")
            if fid not in published_props:
                errors.append(f"props profile {fid!r} missing from published_metrics_props.json")
            if fid not in hybrid_props:
                errors.append(f"props profile {fid!r} missing from published_metrics_props hybrids")
            provider = fixture.get("embedding_provider")
            if provider != "props-supplied-v1":
                errors.append(
                    f"props profile {fid!r} manifest embedding_provider must be props-supplied-v1"
                )
        elif fid in default_ids:
            if fid not in published_default:
                errors.append(f"default profile {fid!r} missing from published_metrics.json")
            if fid not in hybrid_default:
                errors.append(f"default profile {fid!r} missing from published_metrics hybrids")
        else:
            errors.append(f"profile {fid!r} fixture id not in manifest default/scale/props tiers")

        need = profile.get("need_graph")
        if isinstance(need, dict):
            jsonl = fixture_jsonl_path(fixture, ROOT)
            if jsonl.is_file():
                node_ids = node_ids_in_fixture_jsonl(jsonl)
                start_id = need.get("start_id")
                if isinstance(start_id, str) and start_id not in node_ids:
                    errors.append(
                        f"profile {fid!r} need_graph.start_id {start_id!r} not in fixture nodes"
                    )
                evidence = need.get("required_evidence")
                if isinstance(evidence, list):
                    for ev in evidence:
                        if isinstance(ev, str) and ev not in node_ids:
                            errors.append(
                                f"profile {fid!r} need_graph.required_evidence {ev!r} "
                                f"not in fixture nodes"
                            )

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