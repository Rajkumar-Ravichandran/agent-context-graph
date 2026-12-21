from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from acg.context import build_context
from acg.ingest import ingest_jsonl
from acg.store import GraphStore

ROOT = Path(__file__).resolve().parents[1]
SKETCH = ROOT / "examples" / "sketch" / "nodes.jsonl"


def _acg_exe() -> Path:
    exe = ROOT / ".venv" / "bin" / "acg"
    if exe.exists():
        return exe
    found = shutil.which("acg")
    return Path(found) if found else exe


def test_cli_context_json_matches_build_context(tmp_path: Path) -> None:
    db = tmp_path / "cli.db"
    store = GraphStore(db)
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    del store
    expected = build_context(
        GraphStore(db),
        namespace="demo",
        task="payments auth middleware",
        max_depth=2,
        use_embedding=False,
    )
    proc = subprocess.run(
        [
            str(_acg_exe()),
            "context",
            "--db",
            str(db),
            "--namespace",
            "demo",
            "--task",
            "payments auth middleware",
            "--depth",
            "2",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    cli_body = json.loads(proc.stdout)
    assert cli_body == expected


def test_cli_context_hybrid_embedding_matches_build_context(tmp_path: Path) -> None:
    db = tmp_path / "hybrid-cli.db"
    store = GraphStore(db)
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    del store
    expected = build_context(
        GraphStore(db),
        namespace="demo",
        task="payments auth middleware",
        max_depth=2,
        use_embedding=True,
    )
    proc = subprocess.run(
        [
            str(_acg_exe()),
            "context",
            "--db",
            str(db),
            "--namespace",
            "demo",
            "--task",
            "payments auth middleware",
            "--depth",
            "2",
            "--hybrid-embedding",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    cli_body = json.loads(proc.stdout)
    assert cli_body == expected
    assert cli_body["use_embedding"] is True