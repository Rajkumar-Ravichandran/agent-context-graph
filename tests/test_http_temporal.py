from __future__ import annotations

import json
import threading
import time
import urllib.request
from pathlib import Path

from acg.http_server import run_http
from acg.ingest import ingest_jsonl
from acg.store import GraphStore
from acg.temporal import as_of_payload, history_payload, temporal_summary_payload

ROOT = Path(__file__).resolve().parents[1]
SKETCH = ROOT / "examples" / "sketch" / "nodes.jsonl"


def _get(port: int, path: str) -> dict:
    with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=3) as resp:
        return json.loads(resp.read().decode())


def test_http_v1_history_matches_history_payload(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "hist.db")
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    expected = json.loads(
        json.dumps(
            history_payload(store, "demo", "function:auth-middleware"),
            sort_keys=True,
        )
    )
    port = 18810
    thread = threading.Thread(
        target=run_http,
        kwargs={"store": store, "host": "127.0.0.1", "port": port, "default_namespace": "demo"},
        daemon=True,
    )
    thread.start()
    time.sleep(0.15)
    body = _get(port, "/v1/history?namespace=demo&id=function:auth-middleware")
    assert body == expected


def test_http_v1_as_of_matches_as_of_payload(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "asof.db")
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    at_ts = "2025-12-01T00:00:00Z"
    expected = json.loads(
        json.dumps(
            as_of_payload(store, "demo", "decision:auth-middleware", at_ts),
            sort_keys=True,
        )
    )
    port = 18811
    thread = threading.Thread(
        target=run_http,
        kwargs={"store": store, "host": "127.0.0.1", "port": port, "default_namespace": "demo"},
        daemon=True,
    )
    thread.start()
    time.sleep(0.15)
    body = _get(
        port,
        f"/v1/as-of?namespace=demo&id=decision:auth-middleware&at_ts={at_ts}",
    )
    assert body == expected


def test_http_v1_temporal_summary_matches_payload(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "tsum.db")
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    entity_id = "function:auth-middleware"
    expected = json.loads(
        json.dumps(
            temporal_summary_payload(store, "demo", entity_id),
            sort_keys=True,
        )
    )
    port = 18815
    thread = threading.Thread(
        target=run_http,
        kwargs={"store": store, "host": "127.0.0.1", "port": port, "default_namespace": "demo"},
        daemon=True,
    )
    thread.start()
    time.sleep(0.15)
    body = _get(port, f"/v1/temporal-summary?namespace=demo&id={entity_id}")
    assert body == expected
    assert entity_id in body["summary"]