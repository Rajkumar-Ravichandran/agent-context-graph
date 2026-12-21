from __future__ import annotations

import json
from pathlib import Path

import pytest

pytest.importorskip("mcp")

from acg.bench import load_manifest
from acg.context import build_context
from acg.ingest import ingest_jsonl
from acg.store import GraphStore

from bench_hybrid_cases import BENCH_HYBRID_FIXTURE_IDS

ROOT = Path(__file__).resolve().parents[1]


def _fixture(fixture_id: str) -> dict:
    for row in load_manifest()["fixtures"]:
        if row["id"] == fixture_id:
            return row
    raise AssertionError(f"missing manifest fixture {fixture_id!r}")


def _mcp_context(store: GraphStore, *, namespace: str, task: str, depth: int) -> dict:
    payload = build_context(
        store,
        namespace=namespace,
        task=task,
        max_depth=depth,
        use_embedding=True,
    )
    return json.loads(json.dumps(payload, sort_keys=True))


@pytest.mark.parametrize("fixture_id", BENCH_HYBRID_FIXTURE_IDS)
def test_mcp_hybrid_context_on_bench_matches_build_context(
    tmp_path: Path,
    fixture_id: str,
) -> None:
    fixture = _fixture(fixture_id)
    ns = str(fixture["namespace"])
    path = ROOT / fixture["path"]
    task = str(fixture["task"])
    depth = int(fixture.get("max_depth", 2))

    store = GraphStore(tmp_path / f"mcp-bench-hybrid-{fixture_id}.db")
    store.init_schema()
    ingest_jsonl(store, path, namespace=ns, strict_edges=True)

    expected = build_context(
        store,
        namespace=ns,
        task=task,
        max_depth=depth,
        use_embedding=True,
    )
    roundtrip = _mcp_context(store, namespace=ns, task=task, depth=depth)
    assert roundtrip == expected
    assert roundtrip["use_embedding"] is True
    assert "embedding" in roundtrip["weights"]