from __future__ import annotations

import json
import os
import threading
import time
import urllib.request
from pathlib import Path

from acg.bench import load_manifest
from acg.context import build_context
from acg.http_server import run_http
from acg.ingest import ingest_jsonl
from acg.store import GraphStore

ROOT = Path(__file__).resolve().parents[1]
FIXTURE_ID = "auth-middleware-props-supplied"
TASK_QUERY = "payments+auth+middleware"


def _fixture() -> dict:
    for row in load_manifest()["fixtures"]:
        if row["id"] == FIXTURE_ID:
            return row
    raise AssertionError(f"missing manifest fixture {FIXTURE_ID!r}")


def _get(port: int, path: str) -> dict:
    with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=3) as resp:
        return json.loads(resp.read().decode())


def test_http_hybrid_context_on_props_supplied_matches_build_context(tmp_path: Path) -> None:
    fixture = _fixture()
    ns = str(fixture["namespace"])
    path = ROOT / fixture["path"]
    provider = str(fixture["embedding_provider"])
    task = str(fixture["task"])
    depth = int(fixture.get("max_depth", 2))

    store = GraphStore(tmp_path / "props-http.db")
    store.init_schema()
    ingest_jsonl(store, path, namespace=ns, strict_edges=True)

    port = 18813
    thread = threading.Thread(
        target=run_http,
        kwargs={
            "store": store,
            "host": "127.0.0.1",
            "port": port,
            "default_namespace": ns,
        },
        daemon=True,
    )
    thread.start()
    time.sleep(0.15)

    old = os.environ.get("ACG_EMBEDDING_PROVIDER")
    os.environ["ACG_EMBEDDING_PROVIDER"] = provider
    try:
        expected = build_context(
            store,
            namespace=ns,
            task=task,
            max_depth=depth,
            use_embedding=True,
        )
        body = _get(
            port,
            f"/v1/context?task={TASK_QUERY}&namespace={ns}&depth={depth}&hybrid_embedding=true",
        )
    finally:
        if old is None:
            os.environ.pop("ACG_EMBEDDING_PROVIDER", None)
        else:
            os.environ["ACG_EMBEDDING_PROVIDER"] = old

    assert body == expected
    assert body["use_embedding"] is True
    assert "embedding" in body["weights"]