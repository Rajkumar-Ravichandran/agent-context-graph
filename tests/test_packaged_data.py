from __future__ import annotations

from pathlib import Path


def test_packaged_json_artifacts_ship_with_wheel() -> None:
    pkg = Path(__file__).resolve().parents[1] / "src" / "acg"
    for name in ("benchmark_manifest.json", "discover_profiles.json"):
        assert (pkg / name).is_file(), name
    bench = pkg / "published_benchmarks" / "published_metrics.json"
    assert bench.is_file(), bench