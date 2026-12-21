from __future__ import annotations

import json
from pathlib import Path

from acg.bench import iter_manifest_fixtures, load_manifest

ROOT = Path(__file__).resolve().parents[1]
BASELINES = ROOT / "data" / "benchmarks" / "baselines.json"


def test_baselines_json_covers_default_manifest_fixtures() -> None:
    manifest = load_manifest()
    default_ids = {f["id"] for f in iter_manifest_fixtures(manifest, include_scale=False)}
    doc = json.loads(BASELINES.read_text(encoding="utf-8"))
    baseline_ids = set(doc.get("fixtures", {}))
    missing = sorted(default_ids - baseline_ids)
    extra = sorted(baseline_ids - default_ids)
    assert not missing, f"baselines.json missing default fixtures: {missing}"
    assert not extra, f"baselines.json extra ids not in default tier: {extra}"
    min_recall = float(manifest.get("min_recall_at_gold", 0.66))
    for fid, floor in doc["fixtures"].items():
        assert floor >= min_recall, fid