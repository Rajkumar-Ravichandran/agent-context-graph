from __future__ import annotations

import json
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path

from acg.http_server import run_http
from acg.ingest import ingest_jsonl
from acg.store import GraphStore

ROOT = Path(__file__).resolve().parents[1]


def _get(port: int, path: str) -> dict:
    with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=3) as resp:
        return json.loads(resp.read().decode())


def test_http_v1_need_graph_check_matches_cli_semantics(tmp_path: Path) -> None:
    port = 18721
    store = GraphStore(tmp_path / "ng.http.db")
    store.init_schema()
    ingest_jsonl(
        store,
        ROOT / "examples/benchmark/audit-export-ladder.jsonl",
        namespace="audexp",
        strict_edges=True,
    )
    thread = threading.Thread(
        target=run_http,
        kwargs={"store": store, "host": "127.0.0.1", "port": port, "default_namespace": "audexp"},
        daemon=True,
    )
    thread.start()
    time.sleep(0.15)
    qs = urllib.parse.urlencode(
        [
            ("namespace", "audexp"),
            ("start_id", "decision:audit-export-policy"),
            ("evidence", "doc:audit-export-runbook"),
            ("evidence", "trace:audit-export-2026-06"),
            ("max_depth", "3"),
        ]
    )
    payload = _get(port, f"/v1/need-graph/check?{qs}")
    assert payload["evidence_ok"] is True
    assert payload["missing_evidence"] == []