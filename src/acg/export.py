"""Portable bundle + TraceBench need-graph export."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .migrations import DB_SCHEMA_VERSION
from .models import SCHEMA_VERSION
from .store import GraphStore


def write_bundle(store: GraphStore, namespace: str, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    data = store.dump_namespace(namespace)
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "db_schema_version": DB_SCHEMA_VERSION,
        "format": "acg-portable-bundle-v4",
        "namespace": namespace,
        "counts": {k: len(v) for k, v in data.items()},
    }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    files = (
        ("nodes", "nodes.jsonl"),
        ("edges", "edges.jsonl"),
        ("events", "events.jsonl"),
        ("revisions", "revisions.jsonl"),
        ("edge_revisions", "edge_revisions.jsonl"),
        ("feedback", "feedback.jsonl"),
    )
    for key, fname in files:
        lines = [json.dumps(row, sort_keys=True) for row in data.get(key, [])]
        (out_dir / fname).write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


def import_bundle(store: GraphStore, in_dir: Path, *, namespace: str | None = None) -> dict[str, Any]:
    manifest_path = in_dir / "manifest.json"
    if not manifest_path.exists():
        raise ValueError("bundle missing manifest.json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    ns = namespace or manifest.get("namespace")
    if not isinstance(ns, str) or not ns.strip():
        raise ValueError("namespace required")
    counts = {
        "nodes": 0,
        "edges": 0,
        "events": 0,
        "revisions": 0,
        "edge_revisions": 0,
        "feedback": 0,
    }
    nodes_path = in_dir / "nodes.jsonl"
    if nodes_path.exists():
        for line in nodes_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            row["namespace"] = ns
            store.restore_node_snapshot(row)
            counts["nodes"] += 1
    edges_path = in_dir / "edges.jsonl"
    if edges_path.exists():
        for line in edges_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            row["namespace"] = ns
            store.restore_edge_snapshot(row)
            counts["edges"] += 1
    events_path = in_dir / "events.jsonl"
    if events_path.exists():
        for line in events_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            row["namespace"] = ns
            store.restore_event_snapshot(row)
            counts["events"] += 1
    revisions_path = in_dir / "revisions.jsonl"
    if revisions_path.exists():
        for line in revisions_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            row["namespace"] = ns
            store.restore_revision_snapshot(row)
            counts["revisions"] += 1
    edge_revisions_path = in_dir / "edge_revisions.jsonl"
    if edge_revisions_path.exists():
        for line in edge_revisions_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            row["namespace"] = ns
            store.restore_edge_revision_snapshot(row)
            counts["edge_revisions"] += 1
    feedback_path = in_dir / "feedback.jsonl"
    if feedback_path.exists():
        for line in feedback_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            row["namespace"] = ns
            store.restore_feedback_snapshot(row)
            counts["feedback"] += 1
    return {"status": "ok", "namespace": ns, "format": manifest.get("format"), **counts}


def export_tracebench_need_graph(
    store: GraphStore,
    *,
    namespace: str,
    benchmark_id: str,
    case_id: str,
    start_id: str,
    required_evidence: list[str],
    max_depth: int = 3,
) -> dict[str, Any]:
    """Shape compatible with TraceBench evidence_need_graph sketches."""
    from .query import traverse

    walked = traverse(store, namespace=namespace, start_id=start_id, max_depth=max_depth)
    nodes = walked["nodes"]
    edges = walked["edges"]
    graph_nodes = [
        {
            "id": n["id"],
            "label": n["label"],
            "kind": n["kind"],
        }
        for n in nodes
    ]
    graph_edges = [
        {
            "src": e["src_id"],
            "dst": e["dst_id"],
            "rel": e["rel_type"],
        }
        for e in edges
    ]
    return {
        "schema_version": SCHEMA_VERSION,
        "benchmark_id": benchmark_id,
        "case_id": case_id,
        "namespace": namespace,
        "start_id": start_id,
        "required_evidence": sorted(set(required_evidence)),
        "need_graph": {
            "nodes": graph_nodes,
            "edges": graph_edges,
        },
    }
