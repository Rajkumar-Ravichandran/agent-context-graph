from __future__ import annotations

from acg.bench import load_manifest, run_all_fixtures_bench


def test_manifest_loads() -> None:
    from acg.bench import iter_manifest_fixtures

    manifest = load_manifest()
    default = list(iter_manifest_fixtures(manifest, include_scale=False))
    assert len(default) >= 7


def test_all_manifest_fixtures_meet_gate() -> None:
    payload = run_all_fixtures_bench()
    for fixture_id, metrics in payload["fixtures"].items():
        assert metrics["recall_at_gold"] >= payload["min_recall_at_gold"], fixture_id