from __future__ import annotations

from pathlib import Path

import pytest

from acg.validate import validate_jsonl_file

ROOT = Path(__file__).resolve().parents[1]
SKETCH = ROOT / "examples" / "sketch" / "nodes.jsonl"
BAD = ROOT / "tests" / "fixtures" / "bad_edge.jsonl"


def test_sketch_strict_edges_ok() -> None:
    counts = validate_jsonl_file(SKETCH, namespace="demo", strict_edges=True)
    assert counts["nodes"] == 5
    assert counts["edges"] == 3


def test_bad_edge_fails() -> None:
    with pytest.raises(ValueError, match="edge_rules"):
        validate_jsonl_file(BAD, namespace="demo", strict_edges=True)