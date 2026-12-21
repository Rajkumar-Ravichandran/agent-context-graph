from __future__ import annotations

import json
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

from acg.http_server import run_http
from acg.ingest import ingest_jsonl
from acg.store import GraphStore

ROOT = Path(__file__).resolve().parents[1]
SKETCH = ROOT / "examples" / "sketch" / "nodes.jsonl"


def _request(port: int, path: str, token: str | None = None) -> dict:
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=3) as resp:
        return json.loads(resp.read().decode())


def test_serve_bearer_token(tmp_path: Path) -> None:
    db = tmp_path / "h.db"
    store = GraphStore(db)
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    port = 18792
    thread = threading.Thread(
        target=run_http,
        kwargs={
            "store": store,
            "host": "127.0.0.1",
            "port": port,
            "default_namespace": "demo",
            "read_token": "test-secret",
        },
        daemon=True,
    )
    thread.start()
    time.sleep(0.15)
    health = _request(port, "/health")
    assert health["auth_required"] is True
    try:
        _request(port, "/v1/search?q=auth&namespace=demo")
        raised = False
    except urllib.error.HTTPError as exc:
        raised = exc.code == 401
    assert raised
    body = _request(port, "/v1/search?q=auth&namespace=demo", token="test-secret")
    assert "hits" in body