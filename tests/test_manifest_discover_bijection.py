from __future__ import annotations

from acg.bench import iter_manifest_fixtures, load_manifest
from acg.discover_profiles import load_discover_profiles


def test_discover_profiles_cover_every_manifest_fixture_once() -> None:
    manifest = load_manifest()
    all_ids = {
        f["id"]
        for f in iter_manifest_fixtures(manifest, include_scale=True, include_props_embedding=True)
    }
    profile_ids = {p["fixture_id"] for p in load_discover_profiles()["profiles"]}
    assert profile_ids == all_ids


def test_discover_min_recall_matches_published_metrics_spine() -> None:
    profiles_mr = load_discover_profiles().get("min_recall_at_gold")
    import json
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    for name in (
        "published_metrics.json",
        "published_metrics_scale.json",
        "published_metrics_props.json",
    ):
        doc = json.loads((root / "data" / "benchmarks" / name).read_text(encoding="utf-8"))
        assert doc.get("min_recall_at_gold") == profiles_mr