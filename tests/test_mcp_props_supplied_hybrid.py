from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from acg.bench import load_manifest
from acg.context import build_context
from acg.ingest import ingest_jsonl
from acg.store import GraphStore

pytest.importorskip("mcp")

ROOT = Path(__file__).resolve().parents[1]
FIXTURE_ID = "auth-middleware-props-supplied"


def _fixture() -> dict:
    for row in load_manifest()["fixtures"]:
        if row["id"] == FIXTURE_ID:
            return row
    raise AssertionError(f"missing manifest fixture {FIXTURE_ID!r}")


def _mcp_context(store: GraphStore, *, namespace: str, task: str, depth: int, hybrid: bool) -> dict:
    payload = build_context(
        store,
        namespace=namespace,
        task=task,
        max_depth=depth,
        use_embedding=hybrid,
    )
    return json.loads(json.dumps(payload, sort_keys=True))


def test_mcp_hybrid_context_on_props_supplied_matches_build_context(tmp_path: Path) -> None:
    fixture = _fixture()
    ns = str(fixture["namespace"])
    path = ROOT / fixture["path"]
    provider = str(fixture["embedding_provider"])
    task = str(fixture["task"])
    depth = int(fixture.get("max_depth", 2))

    store = GraphStore(tmp_path / "props-mcp.db")
    store.init_schema()
    ingest_jsonl(store, path, namespace=ns, strict_edges=True)

    old = os.environ.get("ACG_EMBEDDING_PROVIDER")
    os.environ["ACG_EMBEDDING_PROVIDER"] = provider
    try:
        expected = build_context(
            store,
            namespace=ns,
            task=task,
            max_depth=depth,
            use_embedding=True,
        )
        roundtrip = _mcp_context(store, namespace=ns, task=task, depth=depth, hybrid=True)
    finally:
        if old is None:
            os.environ.pop("ACG_EMBEDDING_PROVIDER", None)
        else:
            os.environ["ACG_EMBEDDING_PROVIDER"] = old

    assert roundtrip == expected
    assert roundtrip["use_embedding"] is True