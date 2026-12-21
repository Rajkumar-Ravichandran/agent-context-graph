from __future__ import annotations

import json
from pathlib import Path

FIXTURE = (
    Path(__file__).resolve().parents[1]
    / "fixtures"
    / "tracebench"
    / "acg-auth-middleware-need-graph.json"
)


def test_tracebench_fixture_shape() -> None:
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert data["benchmark_id"] == "acg-agent-context-v1"
    assert "need_graph" in data
    ids = {n["id"] for n in data["need_graph"]["nodes"]}
    assert "function:auth-middleware" in ids
    for ev in data["required_evidence"]:
        assert ev in ids