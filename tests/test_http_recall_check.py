from __future__ import annotations

import json
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

from acg.http_server import run_http
from acg.store import GraphStore

ROOT = Path(__file__).resolve().parents[1]


def test_http_v1_recall_check_matches_cli_check(tmp_path: Path) -> None:
    port = 18731
    store = GraphStore(tmp_path / "recall-http.db")
    store.init_schema()
    thread = threading.Thread(
        target=run_http,
        kwargs={"store": store, "host": "127.0.0.1", "port": port, "default_namespace": "demo"},
        daemon=True,
    )
    thread.start()
    time.sleep(0.15)
    with urllib.request.urlopen(f"http://127.0.0.1:{port}/v1/recall/check", timeout=3) as resp:
        http_payload = json.loads(resp.read().decode())
    cli_proc = subprocess.run(
        [sys.executable, "-m", "acg.cli", "recall-report", "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        env={**__import__("os").environ, "PYTHONPATH": str(ROOT / "src")},
        check=True,
    )
    cli_payload = json.loads(cli_proc.stdout)
    assert http_payload["recall_ok"] == cli_payload["recall_ok"]
    assert http_payload["below_baseline_floor"] == cli_payload["below_baseline_floor"]
    assert http_payload["default_fixture_count"] == cli_payload["default_fixture_count"]