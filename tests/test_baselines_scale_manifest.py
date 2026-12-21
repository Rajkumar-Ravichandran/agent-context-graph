from __future__ import annotations

import json
from pathlib import Path

from acg.bench import iter_manifest_fixtures, load_manifest

ROOT = Path(__file__).resolve().parents[1]
BASELINES = ROOT / "data" / "benchmarks" / "baselines_scale.json"


def _scale_fixture_ids(manifest: dict) -> set[str]:
    return {
        f["id"]
        for f in iter_manifest_fixtures(manifest, include_scale=True)
        if f.get("tier") == "scale"
    }


def test_baselines_scale_json_covers_scale_manifest_fixtures() -> None:
    manifest = load_manifest()
    scale_ids = _scale_fixture_ids(manifest)
    doc = json.loads(BASELINES.read_text(encoding="utf-8"))
    baseline_ids = set(doc.get("fixtures", {}))
    missing = sorted(scale_ids - baseline_ids)
    extra = sorted(baseline_ids - scale_ids)
    assert not missing, f"baselines_scale.json missing scale fixtures: {missing}"
    assert not extra, f"baselines_scale.json extra ids not in scale tier: {extra}"
    min_recall = float(manifest.get("min_recall_at_gold", 0.66))
    for fid, floor in doc["fixtures"].items():
        assert floor >= min_recall, fid