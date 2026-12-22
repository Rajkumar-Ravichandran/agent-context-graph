from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from acg.discover_profiles import load_discover_profiles
from acg.ingest import ingest_jsonl
from acg.need_graph import check_need_graph_evidence
from acg.store import GraphStore

ROOT = Path(__file__).resolve().parents[1]


def _profile(fixture_id: str) -> dict:
    for row in load_discover_profiles()["profiles"]:
        if row["fixture_id"] == fixture_id:
            return row
    raise AssertionError(fixture_id)


def test_check_need_graph_evidence_ok_on_policy_ladder(tmp_path: Path) -> None:
    profile = _profile("audit-export-ladder")
    need = profile["need_graph"]
    fixture_path = ROOT / "examples/benchmark/audit-export-ladder.jsonl"
    store = GraphStore(tmp_path / "ng.db")
    store.init_schema()
    ingest_jsonl(store, fixture_path, namespace="audexp", strict_edges=True)
    payload = check_need_graph_evidence(
        store,
        namespace="audexp",
        start_id=need["start_id"],
        required_evidence=list(need["required_evidence"]),
        max_depth=int(need["max_depth"]),
    )
    assert payload["evidence_ok"] is True
    assert payload["missing_evidence"] == []


def test_check_need_graph_evidence_reports_missing(tmp_path: Path) -> None:
    store = GraphStore(tmp_path / "ng.db")
    store.init_schema()
    ingest_jsonl(
        store,
        ROOT / "examples/benchmark/audit-export-ladder.jsonl",
        namespace="audexp",
        strict_edges=True,
    )
    payload = check_need_graph_evidence(
        store,
        namespace="audexp",
        start_id="decision:audit-export-policy",
        required_evidence=["doc:missing-evidence"],
        max_depth=3,
    )
    assert payload["evidence_ok"] is False
    assert payload["missing_evidence"] == ["doc:missing-evidence"]


def test_need_graph_check_cli_exit_code(tmp_path: Path) -> None:
    db = tmp_path / "c.db"
    store = GraphStore(db)
    store.init_schema()
    ingest_jsonl(
        store,
        ROOT / "examples/benchmark/audit-export-ladder.jsonl",
        namespace="audexp",
        strict_edges=True,
    )
    ok = subprocess.run(
        [
            sys.executable,
            "-m",
            "acg.cli",
            "need-graph",
            "check",
            "--db",
            str(db),
            "--namespace",
            "audexp",
            "--start-id",
            "decision:audit-export-policy",
            "--evidence",
            "doc:audit-export-runbook",
            "--evidence",
            "trace:audit-export-2026-06",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        env={**__import__("os").environ, "PYTHONPATH": str(ROOT / "src")},
    )
    assert ok.returncode == 0, ok.stderr
    payload = json.loads(ok.stdout)
    assert payload["evidence_ok"] is True


def test_mcp_tool_name_referenced_for_parity() -> None:
    assert "contextgraph_need_graph_check" in (ROOT / "src" / "acg" / "mcp_server.py").read_text(
        encoding="utf-8"
    )