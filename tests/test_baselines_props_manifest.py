from __future__ import annotations

import json
from pathlib import Path

from acg.bench import load_manifest

ROOT = Path(__file__).resolve().parents[1]
BASELINES = ROOT / "data" / "benchmarks" / "baselines_props.json"


def _props_fixture_ids(manifest: dict) -> set[str]:
    return {f["id"] for f in manifest["fixtures"] if f.get("tier") == "props_embedding"}


def test_baselines_props_json_covers_props_manifest_fixtures() -> None:
    manifest = load_manifest()
    props_ids = _props_fixture_ids(manifest)
    doc = json.loads(BASELINES.read_text(encoding="utf-8"))
    baseline_ids = set(doc.get("fixtures", {}))
    missing = sorted(props_ids - baseline_ids)
    extra = sorted(baseline_ids - props_ids)
    assert not missing, f"baselines_props.json missing props fixtures: {missing}"
    assert not extra, f"baselines_props.json extra ids not in props tier: {extra}"
    min_recall = float(manifest.get("min_recall_at_gold", 0.66))
    for fid, floor in doc["fixtures"].items():
        assert floor >= min_recall, fid