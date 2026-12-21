from __future__ import annotations

from pathlib import Path

from acg.context import build_context
from acg.ingest import ingest_jsonl
from acg.store import GraphStore

ROOT = Path(__file__).resolve().parents[1]
SKETCH = ROOT / "examples" / "sketch" / "nodes.jsonl"


def _store(tmp_path: Path) -> GraphStore:
    store = GraphStore(tmp_path / "fusion.db")
    store.init_schema()
    ingest_jsonl(store, SKETCH, namespace="demo", strict_edges=True)
    return store


def test_context_fusion_exposes_decomposed_scores_without_embedding(tmp_path: Path) -> None:
    store = _store(tmp_path)
    out = build_context(
        store,
        namespace="demo",
        task="payments auth middleware",
        max_depth=2,
        use_embedding=False,
        limit=8,
    )
    weights = out["weights"]
    assert "fts" in weights and "graph_proximity" in weights
    assert "embedding" not in weights
    assert out["use_embedding"] is False
    assert out["nodes"]
    w_fts, w_graph = weights["fts"], weights["graph_proximity"]
    for row in out["nodes"]:
        scores = row["scores"]
        assert set(scores) >= {"fts", "graph_proximity", "combined"}
        assert "embedding" not in scores
        expected = w_fts * scores["fts"] + w_graph * scores["graph_proximity"]
        assert abs(scores["combined"] - round(expected, 6)) < 1e-5


def test_context_fusion_includes_embedding_channel_when_enabled(tmp_path: Path) -> None:
    store = _store(tmp_path)
    out = build_context(
        store,
        namespace="demo",
        task="payments auth middleware",
        max_depth=2,
        use_embedding=True,
        limit=8,
    )
    weights = out["weights"]
    assert "embedding" in weights
    assert out["use_embedding"] is True
    assert out["embedding_model"]
    w_fts, w_graph, w_emb = (
        weights["fts"],
        weights["graph_proximity"],
        weights["embedding"],
    )
    for row in out["nodes"]:
        scores = row["scores"]
        assert "embedding" in scores
        expected = (
            w_fts * scores["fts"]
            + w_graph * scores["graph_proximity"]
            + w_emb * scores["embedding"]
        )
        assert abs(scores["combined"] - round(expected, 6)) < 1e-5