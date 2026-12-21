from __future__ import annotations

import json
from pathlib import Path

import pytest

pytest.importorskip("mcp")

from acg.bench import load_manifest
from acg.ingest import ingest_jsonl
from acg.store import GraphStore
from acg.temporal import history_payload

from bench_policy_cases import BENCH_POLICY_CASES

ROOT = Path(__file__).resolve().parents[1]


def _fixture(fixture_id: str) -> dict:
    for row in load_manifest()["fixtures"]:
        if row["id"] == fixture_id:
            return row
    raise AssertionError(f"missing manifest fixture {fixture_id!r}")


def _mcp_history(store: GraphStore, namespace: str, entity_id: str) -> dict:
    payload = history_payload(store, namespace, entity_id)
    return json.loads(json.dumps(payload, sort_keys=True))


@pytest.mark.parametrize(
    "fixture_id,policy_id,valid_from,before,port",
    BENCH_POLICY_CASES,
)
def test_mcp_history_on_bench_policy_matches_payload(
    tmp_path: Path,
    fixture_id: str,
    policy_id: str,
    valid_from: str,
    before: str,
    port: int,
) -> None:
    del valid_from, before, port
    fixture = _fixture(fixture_id)
    ns = str(fixture["namespace"])
    path = ROOT / fixture["path"]
    store = GraphStore(tmp_path / f"mcp-bench-policy-hist-{fixture_id}.db")
    store.init_schema()
    ingest_jsonl(store, path, namespace=ns, strict_edges=True)

    body = _mcp_history(store, ns, policy_id)
    expected = json.loads(json.dumps(history_payload(store, ns, policy_id), sort_keys=True))
    assert body == expected
    assert body["current"] is not None
    assert body["events"]