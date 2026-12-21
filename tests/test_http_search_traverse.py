from __future__ import annotations

import json
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

from acg.http_server import run_http
from acg.ingest import ingest_jsonl
from acg.query import traverse
from acg.store import GraphStore

ROOT = Path(__file__).resolve().parents[1]
SKETCH = ROOT / "examples" / "sketch" / "nodes.jsonl"


def _get(port: int, path: str) -> dict:
    with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=3) as resp:
        return json.loads(resp.read().decode())


def _server(store: GraphStore, port: int) -> threading.Thread:
    thread = threading.Thread(
        target=run_http,
        kwargs={"store": store, "host": "127.0.0.1", "port": port, "default_namespace": "demo"},
        daemon=True,
    )
    thread.start()
    time.sleep(0.15)
    return thread


def test_http_v1_search_matches_store_fts(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "search.db")
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    expected_hits = store.search_fts("demo", "payments auth")
    port = 18798
    _server(store, port)
    q = urllib.parse.quote("payments auth")
    body = _get(port, f"/v1/search?namespace=demo&q={q}")
    assert body["hits"] == expected_hits


def test_http_v1_traverse_matches_traverse_helper(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "trav.db")
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    expected = traverse(
        store,
        namespace="demo",
        start_id="function:auth-middleware",
        max_depth=2,
    )
    port = 18799
    _server(store, port)
    start = urllib.parse.quote("function:auth-middleware")
    body = _get(port, f"/v1/traverse?namespace=demo&from={start}&depth=2")
    assert body == expected