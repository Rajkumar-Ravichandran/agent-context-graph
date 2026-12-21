from __future__ import annotations

from pathlib import Path

from acg.ingest import ingest_jsonl
from acg.store import GraphStore
from acg.temporal import as_of_payload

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


def test_as_of_payload_reads_revision_not_current_label(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "rev.db")
    store.init_schema()
    store.upsert_node({
        "id": "memory:rev",
        "namespace": "demo",
        "kind": "memory",
        "label": "before",
        "props": {"v": 1},
    })
    store.upsert_node({
        "id": "memory:rev",
        "namespace": "demo",
        "kind": "memory",
        "label": "after",
        "props": {"v": 2},
    })
    rev_ts = store.list_revisions("demo", "memory:rev")[0]["revision_ts"]
    assert store.get_node("demo", "memory:rev")["label"] == "after"
    payload = as_of_payload(store, "demo", "memory:rev", rev_ts)
    assert payload["node"] is not None
    assert payload["node"]["label"] == "before"