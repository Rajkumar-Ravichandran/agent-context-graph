from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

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


def test_as_of_payload_uses_historical_and_current_update_boundaries(
    tmp_path: Path,
) -> None:
    store = GraphStore(tmp_path / "rev.db")
    store.init_schema()
    with patch(
        "acg.store._utc_now",
        side_effect=[
            "2026-01-01T00:00:00+00:00",
            "2026-01-02T00:00:00+00:00",
        ],
    ):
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
    before_update = as_of_payload(store, "demo", "memory:rev", "2026-01-01T12:00:00Z")
    at_update = as_of_payload(
        store,
        "demo",
        "memory:rev",
        rev_ts.replace("+00:00", "Z"),
    )
    assert before_update["node"] is not None
    assert before_update["node"]["label"] == "before"
    historical_hits = store.search_fts_as_of(
        "demo", "before", "2026-01-01T12:00:00Z"
    )
    assert [hit["node"]["label"] for hit in historical_hits] == ["before"]
    assert at_update["node"] is not None
    assert at_update["node"]["label"] == "before"
    after_update = store.get_node_as_of(
        "demo", "memory:rev", "2026-01-02T00:00:01Z"
    )
    assert after_update is not None and after_update["label"] == "after"


def test_temporal_fts_uses_porter_stemming_for_historical_labels(
    tmp_path: Path,
) -> None:
    store = GraphStore(tmp_path / "stemmed-revision.db")
    store.init_schema()
    store.restore_node_snapshot({
        "namespace": "demo",
        "id": "memory:deploy",
        "kind": "memory",
        "label": "Current service region south",
        "props": {},
        "created_at": "2024-01-01T00:00:00Z",
    })
    store.restore_revision_snapshot({
        "namespace": "demo",
        "node_id": "memory:deploy",
        "kind": "memory",
        "label": "Service deploys in region north",
        "props": {},
        "valid_from": None,
        "valid_to": None,
        "revision_ts": "2025-01-01T00:00:00Z",
    })

    hits = store.search_fts_as_of(
        "demo",
        "deploy",
        "2024-06-01T00:00:00Z",
    )

    assert [hit["node"]["label"] for hit in hits] == [
        "Service deploys in region north"
    ]


def test_as_of_tracks_multiple_updates_and_creation_boundary(
    tmp_path: Path,
) -> None:
    store = GraphStore(tmp_path / "multiple-revisions.db")
    store.init_schema()
    timestamps = iter([
        "2026-01-01T00:00:00+00:00",
        "2026-01-02T00:00:00+00:00",
        "2026-01-03T00:00:00+00:00",
    ])
    with patch("acg.store._utc_now", side_effect=lambda: next(timestamps)):
        store.upsert_node({
            "id": "memory:timeline",
            "namespace": "demo",
            "kind": "memory",
            "label": "first",
            "props": {},
        })
        store.upsert_node({
            "id": "memory:timeline",
            "namespace": "demo",
            "kind": "memory",
            "label": "second",
            "props": {},
        })
        store.upsert_node({
            "id": "memory:timeline",
            "namespace": "demo",
            "kind": "memory",
            "label": "third",
            "props": {},
        })

    before_creation = store.get_node_as_of(
        "demo", "memory:timeline", "2025-12-31T23:59:59Z"
    )
    first = store.get_node_as_of("demo", "memory:timeline", "2026-01-01T00:00:00Z")
    at_second_update = store.get_node_as_of(
        "demo", "memory:timeline", "2026-01-02T00:00:00Z"
    )
    after_second_update = store.get_node_as_of(
        "demo", "memory:timeline", "2026-01-02T00:00:01Z"
    )
    at_third_update = store.get_node_as_of(
        "demo", "memory:timeline", "2026-01-03T00:00:00Z"
    )
    after_third_update = store.get_node_as_of(
        "demo", "memory:timeline", "2026-01-03T00:00:01Z"
    )

    assert before_creation is None
    assert first is not None and first["label"] == "first"
    assert at_second_update is not None and at_second_update["label"] == "first"
    assert after_second_update is not None and after_second_update["label"] == "second"
    assert at_third_update is not None and at_third_update["label"] == "second"
    assert after_third_update is not None and after_third_update["label"] == "third"


def test_as_of_orders_updates_with_the_same_timestamp_by_revision_id(
    tmp_path: Path,
) -> None:
    store = GraphStore(tmp_path / "same-timestamp.db")
    store.init_schema()
    timestamps = iter([
        "2026-02-01T00:00:00+00:00",
        "2026-02-02T00:00:00+00:00",
        "2026-02-02T00:00:00+00:00",
    ])
    with patch("acg.store._utc_now", side_effect=lambda: next(timestamps)):
        for label in ("first", "second", "third"):
            store.upsert_node({
                "id": "memory:collision",
                "namespace": "demo",
                "kind": "memory",
                "label": label,
                "props": {},
            })

    before = store.get_node_as_of(
        "demo", "memory:collision", "2026-02-01T12:00:00Z"
    )
    at_boundary = store.get_node_as_of(
        "demo", "memory:collision", "2026-02-02T00:00:00Z"
    )
    after = store.get_node_as_of(
        "demo", "memory:collision", "2026-02-02T00:00:01Z"
    )

    assert before is not None and before["label"] == "first"
    assert at_boundary is not None and at_boundary["label"] == "second"
    assert after is not None and after["label"] == "third"
