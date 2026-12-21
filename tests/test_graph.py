from __future__ import annotations

import json
from pathlib import Path

import pytest

from acg.export import export_tracebench_need_graph
from acg.ingest import ingest_jsonl
from acg.query import traverse
from acg.store import GraphStore

ROOT = Path(__file__).resolve().parents[1]
SKETCH = ROOT / "examples" / "sketch" / "nodes.jsonl"


@pytest.fixture
def demo_db(tmp_path: Path) -> tuple[GraphStore, str]:
    db = tmp_path / "test.db"
    store = GraphStore(db)
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    return store, "demo"


def test_traverse_finds_dependents(demo_db: tuple[GraphStore, str]) -> None:
    store, ns = demo_db
    result = traverse(
        store,
        namespace=ns,
        start_id="function:auth-middleware",
        max_depth=2,
    )
    labels = {n["label"] for n in result["nodes"]}
    assert "Checkout API" in labels
    assert "Admin routes" in labels
    assert len(result["paths"]) >= 2


def test_search_team(demo_db: tuple[GraphStore, str]) -> None:
    store, ns = demo_db
    hits = store.search_keyword(ns, "Payments")
    assert any(h["id"] == "team:payments" for h in hits)


def test_export_tracebench_shape(demo_db: tuple[GraphStore, str], tmp_path: Path) -> None:
    store, ns = demo_db
    payload = export_tracebench_need_graph(
        store,
        namespace=ns,
        benchmark_id="acg-sketch-v1",
        case_id="auth-middleware-blast",
        start_id="function:auth-middleware",
        required_evidence=["service:checkout-api", "team:payments"],
    )
    assert payload["schema_version"] == 1
    assert "need_graph" in payload
    assert payload["need_graph"]["nodes"]
    out = tmp_path / "need.json"
    out.write_text(json.dumps(payload), encoding="utf-8")
    loaded = json.loads(out.read_text())
    assert loaded["benchmark_id"] == "acg-sketch-v1"