from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from acg.export import import_bundle, write_bundle
from acg.ingest import ingest_jsonl
from acg.store import GraphStore
from acg.temporal import as_of_payload, history_payload

ROOT = Path(__file__).resolve().parents[1]
SKETCH = ROOT / "examples" / "sketch" / "nodes.jsonl"


def test_bundle_export_import(tmp_path: Path) -> None:
    src_db = tmp_path / "src.db"
    store = GraphStore(src_db)
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    bundle = tmp_path / "bundle"
    write_bundle(store, "demo", bundle)

    dst_db = tmp_path / "dst.db"
    dst = GraphStore(dst_db)
    dst.init_schema()
    import_bundle(dst, bundle)
    node = dst.get_node("demo", "function:auth-middleware")
    assert node is not None


def test_bundle_preserves_temporal_ledger(tmp_path: Path) -> None:
    src_db = tmp_path / "src.db"
    store = GraphStore(src_db)
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    store.upsert_node({
        "id": "memory:bundle-test",
        "namespace": "demo",
        "kind": "memory",
        "label": "v1",
        "props": {"note": "a"},
    })
    store.upsert_node({
        "id": "memory:bundle-test",
        "namespace": "demo",
        "kind": "memory",
        "label": "v2",
        "props": {"note": "b"},
    })
    before_hist = history_payload(store, "demo", "memory:bundle-test")
    bundle = tmp_path / "bundle-temporal"
    write_bundle(store, "demo", bundle)
    assert (bundle / "events.jsonl").is_file()
    assert (bundle / "revisions.jsonl").is_file()

    dst_db = tmp_path / "dst-temporal.db"
    dst = GraphStore(dst_db)
    dst.init_schema()
    result = import_bundle(dst, bundle)
    assert result["events"] >= len(before_hist["events"])
    assert result["revisions"] >= len(before_hist["revisions"])
    after_hist = history_payload(dst, "demo", "memory:bundle-test")
    assert len(after_hist["revisions"]) == len(before_hist["revisions"])
    assert after_hist["current"]["label"] == "v2"
    rev_ts = before_hist["revisions"][0]["revision_ts"]
    asof = as_of_payload(dst, "demo", "memory:bundle-test", rev_ts)
    assert asof["node"] is not None
    assert asof["node"]["label"] == "v1"


def test_bundle_roundtrip_preserves_edge_history(tmp_path: Path) -> None:
    source = GraphStore(tmp_path / "edge-history-src.db")
    source.init_schema()
    for node_id in ("entity:service", "entity:old", "entity:new"):
        source.restore_node_snapshot({
            "namespace": "demo", "id": node_id, "kind": "entity",
            "label": node_id, "props": {}, "created_at": "2023-01-01T00:00:00Z",
        })
    with patch(
        "acg.store._utc_now",
        side_effect=["2024-01-01T00:00:00+00:00", "2025-01-01T00:00:00+00:00"],
    ):
        source.upsert_edge({
            "id": "edge:owner", "namespace": "demo", "src_id": "entity:service",
            "dst_id": "entity:old", "rel_type": "OWNS", "props": {"version": 1},
        })
        source.upsert_edge({
            "id": "edge:owner", "namespace": "demo", "src_id": "entity:service",
            "dst_id": "entity:new", "rel_type": "OWNS", "props": {"version": 2},
        })

    bundle = tmp_path / "edge-history-bundle"
    write_bundle(source, "demo", bundle)
    assert (bundle / "edge_revisions.jsonl").is_file()

    destination = GraphStore(tmp_path / "edge-history-dst.db")
    destination.init_schema()
    result = import_bundle(destination, bundle)

    assert result["edge_revisions"] == 1
    assert destination.list_edge_revisions("demo", "edge:owner")[0]["dst_id"] == "entity:old"
    historical = destination.get_edge_as_of(
        "demo", "edge:owner", "2024-06-01T00:00:00Z"
    )
    assert historical is not None
    assert historical["dst_id"] == "entity:old"
