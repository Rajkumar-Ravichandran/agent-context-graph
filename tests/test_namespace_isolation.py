from __future__ import annotations

from pathlib import Path

from acg.ingest import ingest_jsonl
from acg.store import GraphStore

ROOT = Path(__file__).resolve().parents[1]
SKETCH = ROOT / "examples" / "sketch" / "nodes.jsonl"


def test_search_never_leaks_namespace(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "n.db")
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    other = store.search_fts("other-ns", "payments", limit=8)
    assert other == []
    demo = store.search_fts("demo", "payments", limit=8)
    assert demo