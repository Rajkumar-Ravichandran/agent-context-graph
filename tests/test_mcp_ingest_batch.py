from __future__ import annotations

import json
from pathlib import Path

from acg.ingest import ingest_batch
from acg.store import GraphStore

ROOT = Path(__file__).resolve().parents[1]
SKETCH = ROOT / "examples" / "sketch" / "nodes.jsonl"


def _mcp_ingest_batch_payload(store: GraphStore, namespace: str, records_json: str) -> dict:
    """Same path as MCP contextgraph_ingest_batch."""
    from acg.models import SCHEMA_VERSION

    items = json.loads(records_json)
    if not isinstance(items, list):
        raise ValueError("records_json must be a JSON array")
    counts = ingest_batch(store, items, namespace=namespace)
    return json.loads(json.dumps({"schema_version": SCHEMA_VERSION, **counts}, sort_keys=True))


def test_mcp_ingest_batch_loads_sketch_nodes(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "mcp-ingest.db")
    store.init_schema()
    lines = [
        json.loads(raw)
        for raw in SKETCH.read_text(encoding="utf-8").splitlines()
        if raw.strip()
    ]
    payload = _mcp_ingest_batch_payload(store, "demo", json.dumps(lines))
    assert payload["nodes"] >= 3
    node = store.get_node("demo", "function:auth-middleware")
    assert node is not None
    assert node["label"]