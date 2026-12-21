from __future__ import annotations

from acg.bench import iter_manifest_fixtures, load_manifest, run_fixture


def test_props_embedding_fixture_excluded_by_default() -> None:
    manifest = load_manifest()
    default_ids = {f["id"] for f in iter_manifest_fixtures(manifest)}
    assert "auth-middleware-props-supplied" not in default_ids
    with_props = {f["id"] for f in iter_manifest_fixtures(manifest, include_props_embedding=True)}
    assert "auth-middleware-props-supplied" in with_props


def test_props_supplied_fixture_hybrid_recall_gate() -> None:
    import tempfile
    from pathlib import Path

    manifest = load_manifest()
    fixture = next(
        f
        for f in iter_manifest_fixtures(manifest, include_props_embedding=True)
        if f["id"] == "auth-middleware-props-supplied"
    )
    db = Path(tempfile.mkdtemp()) / "props.db"
    metrics = run_fixture(fixture, db=db, use_embedding=True)
    assert metrics["recall_at_gold"] >= float(manifest["min_recall_at_gold"])
    assert fixture["embedding_provider"] == "props-supplied-v1"