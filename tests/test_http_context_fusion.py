from __future__ import annotations

import json
import threading
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlencode

from acg.context import build_context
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
