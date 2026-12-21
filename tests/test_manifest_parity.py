from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_benchmark_manifests_match() -> None:
    a = json.loads((ROOT / "data/benchmarks/manifest.json").read_text())
    b = json.loads((ROOT / "src/acg/benchmark_manifest.json").read_text())
    assert a == b