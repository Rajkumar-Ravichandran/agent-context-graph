from __future__ import annotations

import json
from pathlib import Path

import pytest

pytest.importorskip("mcp")

from acg.bench import load_manifest
from acg.ingest import ingest_jsonl
from acg.store import GraphStore
from acg.temporal import as_of_payload

from bench_policy_cases import BENCH_POLICY_CASES

ROOT = Path(__file__).resolve().parents[1]


def _fixture(fixture_id: str) -> dict:
    for row in load_manifest()["fixtures"]:
        if row["id"] == fixture_id:
            return row
    raise AssertionError(f"missing manifest fixture {fixture_id!r}")


def _mcp_as_of(store: GraphStore, namespace: str, entity_id: str, at_ts: str) -> dict:
    payload = as_of_payload(store, namespace, entity_id, at_ts)
    return json.loads(json.dumps(payload, sort_keys=True))


@pytest.mark.parametrize(
    "fixture_id,policy_id,valid_from,before,port",
    BENCH_POLICY_CASES,
)
def test_mcp_as_of_on_bench_policy_matches_payload(
    tmp_path: Path,
    fixture_id: str,
    policy_id: str,
    valid_from: str,
    before: str,
    port: int,
) -> None:
    del port
    fixture = _fixture(fixture_id)
    ns = str(fixture["namespace"])
    path = ROOT / fixture["path"]
    store = GraphStore(tmp_path / f"mcp-bench-policy-{fixture_id}.db")
    store.init_schema()
    ingest_jsonl(store, path, namespace=ns, strict_edges=True)

    before_body = _mcp_as_of(store, ns, policy_id, before)
    at_body = _mcp_as_of(store, ns, policy_id, valid_from)
    assert before_body["node"] is None
    assert at_body["node"] is not None
    assert before_body == json.loads(json.dumps(as_of_payload(store, ns, policy_id, before), sort_keys=True))
    assert at_body == json.loads(json.dumps(as_of_payload(store, ns, policy_id, valid_from), sort_keys=True))