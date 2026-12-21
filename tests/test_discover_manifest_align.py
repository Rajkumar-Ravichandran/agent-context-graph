from __future__ import annotations

from acg.bench import iter_manifest_fixtures, load_manifest
from acg.discover_profiles import fixture_for_profile, load_discover_profiles


def test_discover_profiles_reference_manifest_fixtures() -> None:
    manifest = load_manifest()
    profiles = load_discover_profiles()
    default_ids = {f["id"] for f in iter_manifest_fixtures(manifest, include_scale=False)}
    props_ids = {
        f["id"]
        for f in iter_manifest_fixtures(manifest, include_props_embedding=True)
        if f.get("tier") == "props_embedding"
    }
    scale_ids = {
        f["id"]
        for f in iter_manifest_fixtures(manifest, include_scale=True)
        if f.get("tier") == "scale"
    }
    profile_ids = {p["fixture_id"] for p in profiles["profiles"]}
    assert default_ids <= profile_ids
    assert profile_ids <= default_ids | props_ids | scale_ids
    for profile in profiles["profiles"]:
        fixture = fixture_for_profile(manifest, profile["fixture_id"])
        assert fixture["id"] in default_ids | props_ids | scale_ids