from __future__ import annotations

from pathlib import Path

from acg.export import import_bundle, write_bundle
from acg.ingest import ingest_jsonl
from acg.store import GraphStore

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