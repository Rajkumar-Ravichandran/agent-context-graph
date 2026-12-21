from __future__ import annotations

import json
import threading
import time
import urllib.request
from pathlib import Path

from acg.bench import load_manifest
from acg.http_server import run_http
from acg.ingest import ingest_jsonl
from acg.store import GraphStore
from acg.temporal import as_of_payload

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


def _get(port: int, path: str) -> dict:
    with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=3) as resp:
        return json.loads(resp.read().decode())


def test_http_v1_as_of_on_bench_policy_matches_payload(tmp_path: Path) -> None:
    fixture = _fixture()
    ns = str(fixture["namespace"])
    path = ROOT / fixture["path"]
    store = GraphStore(tmp_path / "bench-policy.db")
    store.init_schema()
    ingest_jsonl(store, path, namespace=ns, strict_edges=True)

    port = 18812
    thread = threading.Thread(
        target=run_http,
        kwargs={"store": store, "host": "127.0.0.1", "port": port, "default_namespace": ns},
        daemon=True,
    )
    thread.start()
    time.sleep(0.15)

    before_expected = json.loads(json.dumps(as_of_payload(store, ns, POLICY_ID, BEFORE), sort_keys=True))
    at_expected = json.loads(json.dumps(as_of_payload(store, ns, POLICY_ID, VALID_FROM), sort_keys=True))
    before_body = _get(port, f"/v1/as-of?namespace={ns}&id={POLICY_ID}&at_ts={BEFORE}")
    at_body = _get(port, f"/v1/as-of?namespace={ns}&id={POLICY_ID}&at_ts={VALID_FROM}")
    assert before_body == before_expected
    assert at_body == at_expected
    assert before_body["node"] is None
    assert at_body["node"] is not None