from __future__ import annotations

import tempfile
from pathlib import Path

from acg.discover_export import summary_from_portfolio_db
from acg.store import GraphStore


def test_synthetic_hub_40_and_60_coexist_in_portfolio_db() -> None:
    live = summary_from_portfolio_db(Path(tempfile.mkdtemp()) / "ns.db", run_id="acg-portfolio-v1")
    graphs = {g["fixture_id"]: g for g in live["fixture_need_graphs"]}
    assert "synthetic-hub-40" in graphs
    assert "synthetic-hub-60" in graphs
    assert graphs["synthetic-hub-40"]["case_id"] == "synthetic-hub-policy"
    assert graphs["synthetic-hub-60"]["case_id"] == "synthetic-hub-60-policy"
    assert "synthetic-hub-100" in graphs
    assert graphs["synthetic-hub-80"]["case_id"] == "synthetic-hub-80-policy"
    assert graphs["synthetic-hub-100"]["case_id"] == "synthetic-hub-100-policy"
    assert "synthetic-hub-120" in graphs
    assert graphs["synthetic-hub-120"]["case_id"] == "synthetic-hub-120-policy"
    assert "synthetic-hub-140" in graphs
    assert graphs["synthetic-hub-140"]["case_id"] == "synthetic-hub-140-policy"
    assert "synthetic-hub-160" in graphs
    assert graphs["synthetic-hub-160"]["case_id"] == "synthetic-hub-160-policy"


def test_portfolio_namespace_isolates_synth_graphs() -> None:
    db = Path(tempfile.mkdtemp()) / "iso.db"
    summary_from_portfolio_db(db, run_id="acg-portfolio-v1")
    store = GraphStore(db)
    n40 = store.get_node("synth", "entity:service-hub")
    n60 = store.get_node("synth-hub-60", "entity:service-hub")
    n80 = store.get_node("synth-hub-80", "entity:service-hub")
    n100 = store.get_node("synth-hub-100", "entity:service-hub")
    n120 = store.get_node("synth-hub-120", "entity:service-hub")
    n140 = store.get_node("synth-hub-140", "entity:service-hub")
    n160 = store.get_node("synth-hub-160", "entity:service-hub")
    assert n40 is not None
    assert n60 is not None
    assert n80 is not None
    assert n100 is not None
    assert n120 is not None
    assert n140 is not None
    assert n160 is not None
    assert n40["props"].get("seed") == 40
    assert n60["props"].get("seed") == 60
    assert n80["props"].get("seed") == 80
    assert n100["props"].get("seed") == 100
    assert n120["props"].get("seed") == 120
    assert n140["props"].get("seed") == 140
    assert n160["props"].get("seed") == 160


def test_props_supplied_profile_isolated_from_sketch_namespace() -> None:
    db = Path(tempfile.mkdtemp()) / "props-ns.db"
    summary_from_portfolio_db(db, run_id="acg-portfolio-v1")
    store = GraphStore(db)
    sketch = store.get_node("demo", "function:auth-middleware")
    props = store.get_node("demo-props-supplied", "function:auth-middleware")
    assert sketch is not None
    assert props is not None
    assert "_acg_embedding" in props.get("props", {})