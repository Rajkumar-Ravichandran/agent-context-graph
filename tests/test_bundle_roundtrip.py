from __future__ import annotations

from pathlib import Path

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