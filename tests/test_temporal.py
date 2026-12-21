from __future__ import annotations

from pathlib import Path

from acg.ingest import ingest_jsonl
from acg.store import GraphStore

ROOT = Path(__file__).resolve().parents[1]
SKETCH = ROOT / "examples" / "sketch" / "nodes.jsonl"


def test_as_of_respects_valid_from(tmp_path: Path) -> None:
    db = tmp_path / "t.db"
    store = GraphStore(db)
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    before = store.get_node_as_of(
        "demo",
        "decision:auth-middleware",
        "2025-10-01T00:00:00Z",
    )
    after = store.get_node_as_of(
        "demo",
        "decision:auth-middleware",
        "2025-12-01T00:00:00Z",
    )
    assert before is None
    assert after is not None
    assert after["label"].startswith("Require auth")


def test_revision_on_update(tmp_path: Path) -> None:
    db = tmp_path / "t.db"
    store = GraphStore(db)
    store.init_schema()
    store.upsert_node({
        "id": "memory:test",
        "namespace": "demo",
        "kind": "memory",
        "label": "v1",
        "props": {"note": "a"},
    })
    store.upsert_node({
        "id": "memory:test",
        "namespace": "demo",
        "kind": "memory",
        "label": "v2",
        "props": {"note": "b"},
    })
    revs = store.list_revisions("demo", "memory:test")
    assert len(revs) == 1
    assert revs[0]["label"] == "v1"
    events = store.list_events("demo", "memory:test")
    assert any(e.get("detail") for e in events)