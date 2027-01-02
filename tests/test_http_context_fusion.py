from __future__ import annotations

import json
import socket
import threading
import time
import urllib.request
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlencode

from acg.context import build_context
from acg.feedback import task_fingerprint
from acg.http_server import run_http
from acg.ingest import ingest_jsonl
from acg.store import GraphStore

ROOT = Path(__file__).resolve().parents[1]
SKETCH = ROOT / "examples" / "sketch" / "nodes.jsonl"


def _get(port: int, path: str) -> dict:
    with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=3) as resp:
        return json.loads(resp.read().decode())


def test_http_context_returns_explicit_fusion_payload(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "ctx.db")
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    port = 18793
    thread = threading.Thread(
        target=run_http,
        kwargs={
            "store": store,
            "host": "127.0.0.1",
            "port": port,
            "default_namespace": "demo",
        },
        daemon=True,
    )
    thread.start()
    time.sleep(0.15)
    body = _get(port, "/v1/context?task=payments+auth&namespace=demo&depth=2")
    assert "weights" in body and "fts" in body["weights"]
    assert body["nodes"]
    assert "scores" in body["nodes"][0]
    assert "combined" in body["nodes"][0]["scores"]


def test_http_context_can_opt_in_to_task_feedback(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "feedback-http.db")
    store.init_schema()
    label = "deploy service safely"
    for node_id in ("memory:good", "memory:bad"):
        store.restore_node_snapshot({
            "namespace": "demo", "id": node_id, "kind": "memory", "label": label,
            "props": {}, "created_at": "2025-01-01T00:00:00Z",
        })
    store.record_context_feedback(
        namespace="demo", task_key=task_fingerprint(label), node_id="memory:good",
        session_id="http-test", helpful=True,
    )
    port = 18824
    thread = threading.Thread(
        target=run_http,
        kwargs={
            "store": store, "host": "127.0.0.1", "port": port,
            "default_namespace": "demo",
        },
        daemon=True,
    )
    thread.start()
    time.sleep(0.15)
    body = _get(port, "/v1/context?task=deploy+service+safely&use_feedback=true")
    assert body["use_feedback"] is True
    assert body["nodes"][0]["node"]["id"] == "memory:good"


def test_http_context_can_deduplicate_exact_memories(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "dedup-http.db")
    store.init_schema()
    label = "Payments retry deployment status"
    for node_id in ("memory:copy-a", "memory:copy-b"):
        store.restore_node_snapshot(
            {
                "namespace": "demo",
                "id": node_id,
                "kind": "memory",
                "label": label,
                "props": {"value": "ready"},
                "valid_from": None,
                "valid_to": None,
                "created_at": "2025-01-01T00:00:00Z",
            }
        )
    port = 18822
    thread = threading.Thread(
        target=run_http,
        kwargs={
            "store": store,
            "host": "127.0.0.1",
            "port": port,
            "default_namespace": "demo",
        },
        daemon=True,
    )
    thread.start()
    time.sleep(0.15)
    body = _get(
        port,
        "/v1/context?task=Payments+retry+deployment+status&deduplicate_exact=true",
    )
    assert len(body["nodes"]) == 1
    assert len(body["deduplicated_node_ids"]) == 1


def test_http_fts_context_matches_build_context(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "fts-parity.db")
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    expected = build_context(
        store,
        namespace="demo",
        task="payments auth middleware",
        max_depth=2,
        use_embedding=False,
    )
    port = 18796
    thread = threading.Thread(
        target=run_http,
        kwargs={
            "store": store,
            "host": "127.0.0.1",
            "port": port,
            "default_namespace": "demo",
        },
        daemon=True,
    )
    thread.start()
    time.sleep(0.15)
    body = _get(
        port,
        "/v1/context?task=payments+auth+middleware&namespace=demo&depth=2",
    )
    assert body == expected


def test_http_context_at_timestamp_matches_build_context(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "temporal-context.db")
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    at_ts = store.get_node("demo", "function:auth-middleware")["created_at"]
    expected = build_context(
        store,
        namespace="demo",
        task="payments auth middleware",
        at_ts=at_ts,
    )
    port = 18801
    thread = threading.Thread(
        target=run_http,
        kwargs={
            "store": store,
            "host": "127.0.0.1",
            "port": port,
            "default_namespace": "demo",
        },
        daemon=True,
    )
    thread.start()
    time.sleep(0.15)
    query = urlencode({"task": "payments auth middleware", "at_ts": at_ts})
    body = _get(port, f"/v1/context?{query}")
    assert body == expected


def test_http_traverse_at_timestamp_returns_historical_edges(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "temporal-edge-traverse.db")
    store.init_schema()
    for node_id, label in (
        ("entity:service", "service"),
        ("entity:old-owner", "old owner"),
        ("entity:new-owner", "new owner"),
    ):
        store.restore_node_snapshot({
            "namespace": "demo", "id": node_id, "kind": "entity",
            "label": label, "props": {}, "created_at": "2023-01-01T00:00:00Z",
        })
    base_edge = {
        "id": "edge:owner", "namespace": "demo", "src_id": "entity:service",
        "dst_id": "entity:old-owner", "rel_type": "OWNS", "props": {},
    }
    with patch(
        "acg.store._utc_now",
        side_effect=["2024-01-01T00:00:00+00:00", "2025-01-01T00:00:00+00:00"],
    ):
        store.upsert_edge(base_edge)
        store.upsert_edge({**base_edge, "dst_id": "entity:new-owner"})

    with socket.socket() as reservation:
        reservation.bind(("127.0.0.1", 0))
        port = reservation.getsockname()[1]
    thread = threading.Thread(
        target=run_http,
        kwargs={
            "store": store,
            "host": "127.0.0.1",
            "port": port,
            "default_namespace": "demo",
        },
        daemon=True,
    )
    thread.start()
    time.sleep(0.15)

    body = _get(
        port,
        "/v1/traverse?from=entity%3Aservice&depth=1&at_ts=2024-06-01T00%3A00%3A00Z",
    )

    assert body["edges"][0]["dst_id"] == "entity:old-owner"


def test_http_context_hybrid_embedding_query_flag(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "hybrid.db")
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    port = 18794
    thread = threading.Thread(
        target=run_http,
        kwargs={
            "store": store,
            "host": "127.0.0.1",
            "port": port,
            "default_namespace": "demo",
        },
        daemon=True,
    )
    thread.start()
    time.sleep(0.15)
    body = _get(
        port,
        "/v1/context?task=payments+auth&namespace=demo&depth=2&hybrid_embedding=true",
    )
    assert body["use_embedding"] is True
    assert "embedding" in body["weights"]
    assert "embedding" in body["nodes"][0]["scores"]


def test_http_hybrid_context_matches_build_context(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "parity.db")
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    expected = build_context(
        store,
        namespace="demo",
        task="payments auth middleware",
        max_depth=2,
        use_embedding=True,
    )
    port = 18795
    thread = threading.Thread(
        target=run_http,
        kwargs={
            "store": store,
            "host": "127.0.0.1",
            "port": port,
            "default_namespace": "demo",
        },
        daemon=True,
    )
    thread.start()
    time.sleep(0.15)
    body = _get(
        port,
        "/v1/context?task=payments+auth+middleware&namespace=demo&depth=2&hybrid_embedding=true",
    )
    assert body == expected
