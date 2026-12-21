from __future__ import annotations

import json
from pathlib import Path

import pytest

from acg.bench import load_manifest
from acg.ingest import ingest_jsonl
from acg.store import GraphStore
from acg.temporal import temporal_summary_payload

pytest.importorskip("mcp")

ROOT = Path(__file__).resolve().parents[1]
FIXTURE_ID = "model-governance-ladder"
POLICY_ID = "decision:model-approval-policy"


def _fixture() -> dict:
    for row in load_manifest()["fixtures"]:
        if row["id"] == FIXTURE_ID:
            return row
    raise AssertionError(f"missing manifest fixture {FIXTURE_ID!r}")


def test_mcp_temporal_summary_on_bench_policy_matches_payload(tmp_path: Path) -> None:
    fixture = _fixture()
    ns = str(fixture["namespace"])
    path = ROOT / fixture["path"]
    store = GraphStore(tmp_path / "mcp-bench-policy-tsum.db")
    store.init_schema()
    ingest_jsonl(store, path, namespace=ns, strict_edges=True)

    body = json.loads(
        json.dumps(temporal_summary_payload(store, ns, POLICY_ID), sort_keys=True)
    )
    assert POLICY_ID in body["summary"]
    assert "Current label:" in body["summary"]