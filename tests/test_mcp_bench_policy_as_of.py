from __future__ import annotations

import json
from pathlib import Path

import pytest

from acg.bench import load_manifest
from acg.ingest import ingest_jsonl
from acg.store import GraphStore
from acg.temporal import as_of_payload

pytest.importorskip("mcp")

ROOT = Path(__file__).resolve().parents[1]
FIXTURE_ID = "model-governance-ladder"
POLICY_ID = "decision:model-approval-policy"
VALID_FROM = "2025-06-15T00:00:00Z"
BEFORE = "2025-06-14T23:59:59Z"


def _fixture() -> dict:
    for row in load_manifest()["fixtures"]:
        if row["id"] == FIXTURE_ID:
            return row
    raise AssertionError(f"missing manifest fixture {FIXTURE_ID!r}")


def _mcp_as_of(store: GraphStore, namespace: str, entity_id: str, at_ts: str) -> dict:
    payload = as_of_payload(store, namespace, entity_id, at_ts)
    return json.loads(json.dumps(payload, sort_keys=True))


def test_mcp_as_of_on_bench_policy_matches_payload(tmp_path: Path) -> None:
    fixture = _fixture()
    ns = str(fixture["namespace"])
    path = ROOT / fixture["path"]
    store = GraphStore(tmp_path / "mcp-bench-policy.db")
    store.init_schema()
    ingest_jsonl(store, path, namespace=ns, strict_edges=True)

    before = _mcp_as_of(store, ns, POLICY_ID, BEFORE)
    at = _mcp_as_of(store, ns, POLICY_ID, VALID_FROM)
    assert before["node"] is None
    assert at["node"] is not None
    assert before == json.loads(json.dumps(as_of_payload(store, ns, POLICY_ID, BEFORE), sort_keys=True))
    assert at == json.loads(json.dumps(as_of_payload(store, ns, POLICY_ID, VALID_FROM), sort_keys=True))