"""Portable bundle + TraceBench need-graph export."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import SCHEMA_VERSION
from .store import GraphStore


def write_bundle(store: GraphStore, namespace: str, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    data = store.dump_namespace(namespace)
    manifest = {
        "schema_version": SCHEMA_VERSION,
        "format": "acg-portable-bundle-v1",
        "namespace": namespace,
        "counts": {k: len(v) for k, v in data.items()},
    }
    (out_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    for key, fname in (("nodes", "nodes.jsonl"), ("edges", "edges.jsonl"), ("events", "events.jsonl")):
        lines = [json.dumps(row, sort_keys=True) for row in data[key]]
        (out_dir / fname).write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")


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