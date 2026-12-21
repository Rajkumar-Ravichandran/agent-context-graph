from __future__ import annotations

import json
from pathlib import Path

import pytest

from acg.bench import load_manifest
from acg.ingest import ingest_jsonl
from acg.store import GraphStore
from acg.temporal import history_payload

pytest.importorskip("mcp")

ROOT = Path(__file__).resolve().parents[1]
FIXTURE_ID = "model-governance-ladder"
POLICY_ID = "decision:model-approval-policy"


def _fixture() -> dict:
    for row in load_manifest()["fixtures"]:
        if row["id"] == FIXTURE_ID:
            return row
    raise AssertionError(f"missing manifest fixture {FIXTURE_ID!r}")


def _mcp_history(store: GraphStore, namespace: str, entity_id: str) -> dict:
    payload = history_payload(store, namespace, entity_id)
    return json.loads(json.dumps(payload, sort_keys=True))


def test_mcp_history_on_bench_policy_matches_payload(tmp_path: Path) -> None:
    fixture = _fixture()
    ns = str(fixture["namespace"])
    path = ROOT / fixture["path"]
    store = GraphStore(tmp_path / "mcp-bench-policy-hist.db")
    store.init_schema()
    ingest_jsonl(store, path, namespace=ns, strict_edges=True)

    body = _mcp_history(store, ns, POLICY_ID)
    expected = json.loads(json.dumps(history_payload(store, ns, POLICY_ID), sort_keys=True))
    assert body == expected
    assert body["current"] is not None
    assert body["events"]