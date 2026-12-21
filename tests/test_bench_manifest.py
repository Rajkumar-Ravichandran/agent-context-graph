from __future__ import annotations

from acg.bench import load_manifest, run_all_fixtures_bench


def test_manifest_loads() -> None:
    manifest = load_manifest()
    assert len(manifest["fixtures"]) >= 2


def test_all_manifest_fixtures_meet_gate() -> None:
    payload = run_all_fixtures_bench()
    for fixture_id, metrics in payload["fixtures"].items():
        assert metrics["recall_at_gold"] >= payload["min_recall_at_gold"], fixture_id