from __future__ import annotations

import tempfile
from pathlib import Path

from acg.bench import iter_manifest_fixtures, load_manifest, run_all_fixtures_bench, run_fixture
from acg.synthetic_bench import PRESETS, generate_rows, render_jsonl

ROOT = Path(__file__).resolve().parents[1]


def test_scale_tier_excluded_from_default_bench() -> None:
    manifest = load_manifest()
    default_ids = {f["id"] for f in iter_manifest_fixtures(manifest, include_scale=False)}
    scale_ids = {f["id"] for f in iter_manifest_fixtures(manifest, include_scale=True)} - default_ids
    assert scale_ids == {
        "synthetic-hub-60",
        "synthetic-hub-80",
        "synthetic-hub-100",
        "synthetic-hub-120",
        "synthetic-hub-140",
        "synthetic-hub-160",
        "synthetic-hub-180",
        "synthetic-hub-200",
        "synthetic-hub-220",
        "synthetic-hub-240",
        "synthetic-hub-260",
        "synthetic-hub-280",
        "synthetic-hub-300",
        "synthetic-hub-320",
        "synthetic-hub-340",
        "synthetic-hub-360",
        "synthetic-hub-380",
        "synthetic-hub-400",
        "synthetic-hub-420",
    }
    payload = run_all_fixtures_bench(include_scale=False)
    assert "synthetic-hub-60" not in payload["fixtures"]


def test_scale_presets_recall() -> None:
    manifest = load_manifest()
    by_id = {f["id"]: f for f in manifest["fixtures"]}
    for preset_name in (
        "hub-60",
        "hub-80",
        "hub-100",
        "hub-120",
        "hub-140",
        "hub-160",
        "hub-180",
        "hub-200",
        "hub-220",
        "hub-240",
        "hub-260",
        "hub-280",
        "hub-300",
        "hub-320",
        "hub-340",
        "hub-360",
        "hub-380",
        "hub-400",
        "hub-420",
    ):
        spec = PRESETS[preset_name]
        expected = render_jsonl(generate_rows(spec))
        path = ROOT / by_id[spec.fixture_id]["path"]
        assert path.read_text(encoding="utf-8") == expected
        metrics = run_fixture(by_id[spec.fixture_id], db=Path(tempfile.mkdtemp()) / "s.db")
        assert metrics["recall_at_gold"] >= 0.66