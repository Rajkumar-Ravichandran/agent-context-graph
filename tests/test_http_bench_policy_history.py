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
from acg.temporal import history_payload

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
def test_http_v1_history_on_bench_policy_matches_payload(
    tmp_path: Path,
    fixture_id: str,
    policy_id: str,
    valid_from: str,
    before: str,
    port: int,
) -> None:
    del valid_from, before
    fixture = _fixture(fixture_id)
    ns = str(fixture["namespace"])
    path = ROOT / fixture["path"]
    store = GraphStore(tmp_path / f"bench-policy-hist-{fixture_id}.db")
    store.init_schema()
    ingest_jsonl(store, path, namespace=ns, strict_edges=True)

    expected = json.loads(json.dumps(history_payload(store, ns, policy_id), sort_keys=True))

    thread = threading.Thread(
        target=run_http,
        kwargs={"store": store, "host": "127.0.0.1", "port": port + 1, "default_namespace": ns},
        daemon=True,
    )
    thread.start()
    time.sleep(0.15)

    body = _get(port + 1, f"/v1/history?namespace={ns}&id={policy_id}")
    assert body == expected
    assert body["current"] is not None
    assert body["events"]