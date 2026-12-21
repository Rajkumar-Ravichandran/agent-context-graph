from __future__ import annotations

import json
from pathlib import Path

from acg.bench import (
    iter_manifest_fixtures,
    load_manifest,
    run_all_fixtures_bench,
    run_all_fixtures_embedding_bench,
)

ROOT = Path(__file__).resolve().parents[1]
PROPS_PATH = ROOT / "data" / "benchmarks" / "published_metrics_props.json"


def test_props_published_metrics_matches_live_bench() -> None:
    if not PROPS_PATH.is_file():
        return
    published = json.loads(PROPS_PATH.read_text(encoding="utf-8"))
    manifest = load_manifest()
    props_ids = {
        f["id"]
        for f in iter_manifest_fixtures(manifest, include_props_embedding=True)
        if f.get("tier") == "props_embedding"
    }
    live = run_all_fixtures_bench(include_props_embedding=True)
    live_emb = run_all_fixtures_embedding_bench(include_props_embedding=True)
    for fixture_id, exp in published["fixtures"].items():
        assert fixture_id in props_ids
        metrics = live["fixtures"][fixture_id]
        assert metrics["recall_at_gold"] == exp["recall_at_gold"], fixture_id
    for fixture_id, exp in published["fixtures_hybrid_embedding"].items():
        metrics = live_emb["fixtures"][fixture_id]
        assert metrics["recall_at_gold"] == exp["recall_at_gold"], f"emb:{fixture_id}"