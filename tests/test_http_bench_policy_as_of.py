from __future__ import annotations

import json
import threading
import time
import urllib.request
from pathlib import Path

import pytest

from acg.bench import load_manifest
from acg.http_server import run_http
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


def _get(port: int, path: str) -> dict:
    with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=3) as resp:
        return json.loads(resp.read().decode())


@pytest.mark.parametrize(
    "fixture_id,policy_id,valid_from,before,port",
    BENCH_POLICY_CASES,
)
def test_http_v1_as_of_on_bench_policy_matches_payload(
    tmp_path: Path,
    fixture_id: str,
    policy_id: str,
    valid_from: str,
    before: str,
    port: int,
) -> None:
    fixture = _fixture(fixture_id)
    ns = str(fixture["namespace"])
    path = ROOT / fixture["path"]
    store = GraphStore(tmp_path / f"bench-policy-{fixture_id}.db")
    store.init_schema()
    ingest_jsonl(store, path, namespace=ns, strict_edges=True)

    thread = threading.Thread(
        target=run_http,
        kwargs={"store": store, "host": "127.0.0.1", "port": port, "default_namespace": ns},
        daemon=True,
    )
    thread.start()
    time.sleep(0.15)

    before_expected = json.loads(json.dumps(as_of_payload(store, ns, policy_id, before), sort_keys=True))
    at_expected = json.loads(json.dumps(as_of_payload(store, ns, policy_id, valid_from), sort_keys=True))
    before_body = _get(port, f"/v1/as-of?namespace={ns}&id={policy_id}&at_ts={before}")
    at_body = _get(port, f"/v1/as-of?namespace={ns}&id={policy_id}&at_ts={valid_from}")
    assert before_body == before_expected
    assert at_body == at_expected
    assert before_body["node"] is None
    assert at_body["node"] is not None