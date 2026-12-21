from __future__ import annotations

import json
import threading
import time
import urllib.request
from pathlib import Path

from acg.http_server import run_http
from acg.ingest import ingest_jsonl
from acg.store import GraphStore

ROOT = Path(__file__).resolve().parents[1]
SKETCH = ROOT / "examples" / "sketch" / "nodes.jsonl"


def _get(port: int, path: str) -> dict:
    with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=3) as resp:
        return json.loads(resp.read().decode())


def test_http_v1_node_returns_store_node(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "node.db")
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    port = 18797
    thread = threading.Thread(
        target=run_http,
        kwargs={"store": store, "host": "127.0.0.1", "port": port, "default_namespace": "demo"},
        daemon=True,
    )
    thread.start()
    time.sleep(0.15)
    body = _get(port, "/v1/node?namespace=demo&id=function:auth-middleware")
    assert body["node"]["id"] == "function:auth-middleware"
    assert body["node"]["namespace"] == "demo"


def test_openapi_documents_http_routes() -> None:
    text = (ROOT / "docs" / "openapi.yaml").read_text(encoding="utf-8")
    for path in ("/health", "/v1/search", "/v1/traverse", "/v1/context", "/v1/node"):
        assert path in text