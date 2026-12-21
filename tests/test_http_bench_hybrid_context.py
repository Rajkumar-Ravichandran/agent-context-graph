from __future__ import annotations

import json
import threading
import time
import urllib.request
from pathlib import Path

import pytest

from acg.bench import load_manifest
from acg.context import build_context
from acg.http_server import run_http
from acg.ingest import ingest_jsonl
from acg.store import GraphStore

ROOT = Path(__file__).resolve().parents[1]

BENCH_HYBRID_CASES = [
    pytest.param("model-governance-ladder", 18850, id="model-governance-ladder"),
    pytest.param("api-deprecation-ladder", 18851, id="api-deprecation-ladder"),
]


def _fixture(fixture_id: str) -> dict:
    for row in load_manifest()["fixtures"]:
        if row["id"] == fixture_id:
            return row
    raise AssertionError(f"missing manifest fixture {fixture_id!r}")


def _get(port: int, path: str) -> dict:
    with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=3) as resp:
        return json.loads(resp.read().decode())


@pytest.mark.parametrize("fixture_id,port", BENCH_HYBRID_CASES)
def test_http_hybrid_context_on_bench_matches_build_context(
    tmp_path: Path,
    fixture_id: str,
    port: int,
) -> None:
    fixture = _fixture(fixture_id)
    ns = str(fixture["namespace"])
    path = ROOT / fixture["path"]
    task = str(fixture["task"])
    depth = int(fixture.get("max_depth", 2))
    task_query = task.replace(" ", "+")

    store = GraphStore(tmp_path / f"bench-hybrid-{fixture_id}.db")
    store.init_schema()
    ingest_jsonl(store, path, namespace=ns, strict_edges=True)

    expected = build_context(
        store,
        namespace=ns,
        task=task,
        max_depth=depth,
        use_embedding=True,
    )

    thread = threading.Thread(
        target=run_http,
        kwargs={"store": store, "host": "127.0.0.1", "port": port, "default_namespace": ns},
        daemon=True,
    )
    thread.start()
    time.sleep(0.15)

    body = _get(
        port,
        f"/v1/context?task={task_query}&namespace={ns}&depth={depth}&hybrid_embedding=true",
    )
    assert body == expected
    assert body["use_embedding"] is True
    assert "embedding" in body["weights"]