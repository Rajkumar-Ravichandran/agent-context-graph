"""Deterministic 11-node policy ladder bench fixtures (temporal decision + distractors)."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class PolicyLadderSpec:
    fixture_id: str
    namespace: str
    task: str
    valid_from: str
    primary_entity_id: str
    primary_entity_label: str
    secondary_entity_id: str
    secondary_entity_label: str
    portal_entity_id: str
    portal_entity_label: str
    audit_trace_id: str
    audit_trace_label: str
    audit_trace_props: dict[str, Any]
    policy_decision_id: str
    policy_decision_label: str
    banner_decision_id: str
    banner_decision_label: str
    runbook_doc_id: str
    runbook_doc_label: str
    runbook_path: str
    portal_style_doc_id: str
    memory_id: str
    memory_label: str
    knowledge_id: str
    knowledge_label: str
    informed_edge_id: str
    runbook_edge_id: str
    owns_edge_id: str
    portal_doc_edge_id: str
    secondary_calls_edge_id: str
    secondary_calls_dst_id: str
    distractor_trace_id: str
    distractor_trace_label: str
    portal_style_doc_label: str


def generate_rows(spec: PolicyLadderSpec) -> list[dict[str, Any]]:
    ns = spec.namespace
    rows: list[dict[str, Any]] = [
        {
            "record_type": "node",
            "id": spec.primary_entity_id,
            "kind": "entity",
            "label": spec.primary_entity_label,
            "props": {"tier": "critical"},
            "namespace": ns,
        },
        {
            "record_type": "node",
            "id": spec.secondary_entity_id,
            "kind": "entity",
            "label": spec.secondary_entity_label,
            "props": {},
            "namespace": ns,
        },
        {
            "record_type": "node",
            "id": spec.portal_entity_id,
            "kind": "entity",
            "label": spec.portal_entity_label,
            "props": {},
            "namespace": ns,
        },
        {
            "record_type": "node",
            "id": spec.audit_trace_id,
            "kind": "trace",
            "label": spec.audit_trace_label,
            "props": dict(spec.audit_trace_props),
            "namespace": ns,
        },
        {
            "record_type": "node",
            "id": spec.distractor_trace_id,
            "kind": "trace",
            "label": spec.distractor_trace_label,
            "props": {},
            "namespace": ns,
        },
        {
            "record_type": "node",
            "id": spec.policy_decision_id,
            "kind": "decision",
            "label": spec.policy_decision_label,
            "props": {"status": "active"},
            "namespace": ns,
            "valid_from": spec.valid_from,
        },
        {
            "record_type": "node",
            "id": spec.banner_decision_id,
            "kind": "decision",
            "label": spec.banner_decision_label,
            "props": {"status": "active"},
            "namespace": ns,
        },
        {
            "record_type": "node",
            "id": spec.runbook_doc_id,
            "kind": "doc",
            "label": spec.runbook_doc_label,
            "props": {"path": spec.runbook_path},
            "namespace": ns,
        },
        {
            "record_type": "node",
            "id": spec.portal_style_doc_id,
            "kind": "doc",
            "label": spec.portal_style_doc_label,
            "props": {},
            "namespace": ns,
        },
        {
            "record_type": "node",
            "id": spec.memory_id,
            "kind": "memory",
            "label": spec.memory_label,
            "props": {},
            "namespace": ns,
        },
        {
            "record_type": "node",
            "id": spec.knowledge_id,
            "kind": "knowledge",
            "label": spec.knowledge_label,
            "props": {},
            "namespace": ns,
        },
        {
            "record_type": "edge",
            "id": spec.informed_edge_id,
            "src_id": spec.policy_decision_id,
            "dst_id": spec.audit_trace_id,
            "rel_type": "INFORMED_BY",
            "namespace": ns,
        },
        {
            "record_type": "edge",
            "id": spec.runbook_edge_id,
            "src_id": spec.runbook_doc_id,
            "dst_id": spec.policy_decision_id,
            "rel_type": "DOCUMENTS",
            "namespace": ns,
        },
        {
            "record_type": "edge",
            "id": spec.owns_edge_id,
            "src_id": spec.memory_id,
            "dst_id": spec.primary_entity_id,
            "rel_type": "OWNS",
            "namespace": ns,
        },
        {
            "record_type": "edge",
            "id": spec.portal_doc_edge_id,
            "src_id": spec.portal_style_doc_id,
            "dst_id": spec.banner_decision_id,
            "rel_type": "DOCUMENTS",
            "namespace": ns,
        },
        {
            "record_type": "edge",
            "id": spec.secondary_calls_edge_id,
            "src_id": spec.secondary_entity_id,
            "dst_id": spec.secondary_calls_dst_id,
            "rel_type": "CALLS",
            "namespace": ns,
        },
    ]
    return rows


def render_jsonl(spec: PolicyLadderSpec) -> str:
    return "".join(json.dumps(row) + "\n" for row in generate_rows(spec))


_POLICY_LADDER_EXCLUDE = frozenset({"incident-ladder", "release-train"})


def is_policy_ladder_fixture(fixture: dict) -> bool:
    fid = str(fixture.get("id", ""))
    if not fid.endswith("-ladder"):
        return False
    if fixture.get("tier") == "scale":
        return False
    return fid not in _POLICY_LADDER_EXCLUDE


def parse_policy_ladder_rows(
    rows: list[dict[str, Any]],
    *,
    fixture_id: str,
    task: str,
    namespace: str | None = None,
) -> PolicyLadderSpec:
    nodes = [r for r in rows if r.get("record_type") == "node"]
    edges = [r for r in rows if r.get("record_type") == "edge"]
    if len(nodes) != 11 or len(edges) != 5:
        raise ValueError(f"{fixture_id}: expected 11 nodes and 5 edges, got {len(nodes)}/{len(edges)}")
    ns = namespace or str(nodes[0]["namespace"])
    policy = next(n for n in nodes if n["kind"] == "decision" and n.get("valid_from"))
    banner = next(n for n in nodes if n["kind"] == "decision" and not n.get("valid_from"))
    entities = [n for n in nodes if n["kind"] == "entity"]
    owns = next(e for e in edges if e["rel_type"] == "OWNS")
    calls = next(e for e in edges if e["rel_type"] == "CALLS")
    primary = next(n for n in entities if n["id"] == owns["dst_id"])
    secondary = next(n for n in entities if n["id"] == calls["src_id"])
    portal = next(
        n for n in entities if n["id"] not in (primary["id"], secondary["id"])
    )
    informed = next(e for e in edges if e["rel_type"] == "INFORMED_BY")
    traces = [n for n in nodes if n["kind"] == "trace"]
    audit = next(n for n in nodes if n["id"] == informed["dst_id"])
    distractor = next(n for n in traces if n["id"] != audit["id"])
    docs = [n for n in nodes if n["kind"] == "doc"]
    runbook = next(n for n in docs if "path" in (n.get("props") or {}))
    portal_doc = next(n for n in docs if n["id"] != runbook["id"])
    memory = next(n for n in nodes if n["kind"] == "memory")
    knowledge = next(n for n in nodes if n["kind"] == "knowledge")
    runbook_edge = next(
        e for e in edges if e["rel_type"] == "DOCUMENTS" and e["src_id"] == runbook["id"]
    )
    portal_edge = next(
        e for e in edges if e["rel_type"] == "DOCUMENTS" and e["src_id"] == portal_doc["id"]
    )
    return PolicyLadderSpec(
        fixture_id=fixture_id,
        namespace=ns,
        task=task,
        valid_from=str(policy["valid_from"]),
        primary_entity_id=str(primary["id"]),
        primary_entity_label=str(primary["label"]),
        secondary_entity_id=str(secondary["id"]),
        secondary_entity_label=str(secondary["label"]),
        portal_entity_id=str(portal["id"]),
        portal_entity_label=str(portal["label"]),
        audit_trace_id=str(audit["id"]),
        audit_trace_label=str(audit["label"]),
        audit_trace_props=dict(audit.get("props") or {}),
        policy_decision_id=str(policy["id"]),
        policy_decision_label=str(policy["label"]),
        banner_decision_id=str(banner["id"]),
        banner_decision_label=str(banner["label"]),
        runbook_doc_id=str(runbook["id"]),
        runbook_doc_label=str(runbook["label"]),
        runbook_path=str((runbook.get("props") or {})["path"]),
        portal_style_doc_id=str(portal_doc["id"]),
        memory_id=str(memory["id"]),
        memory_label=str(memory["label"]),
        knowledge_id=str(knowledge["id"]),
        knowledge_label=str(knowledge["label"]),
        informed_edge_id=str(informed["id"]),
        runbook_edge_id=str(runbook_edge["id"]),
        owns_edge_id=str(owns["id"]),
        portal_doc_edge_id=str(portal_edge["id"]),
        secondary_calls_edge_id=str(calls["id"]),
        secondary_calls_dst_id=str(calls["dst_id"]),
        distractor_trace_id=str(distractor["id"]),
        distractor_trace_label=str(distractor["label"]),
        portal_style_doc_label=str(portal_doc["label"]),
    )


def load_policy_ladder_presets(root: Any) -> dict[str, PolicyLadderSpec]:
    from pathlib import Path

    from .bench import fixture_jsonl_path, load_manifest

    root_path = Path(root)
    manifest = load_manifest()
    out: dict[str, PolicyLadderSpec] = {}
    for fixture in manifest["fixtures"]:
        if not is_policy_ladder_fixture(fixture):
            continue
        fid = str(fixture["id"])
        path = fixture_jsonl_path(fixture, root_path)
        rows = [
            json.loads(line)
            for line in path.read_text(encoding="utf-8").strip().splitlines()
            if line.strip()
        ]
        out[fid] = parse_policy_ladder_rows(
            rows,
            fixture_id=fid,
            task=str(fixture["task"]),
            namespace=str(fixture["namespace"]),
        )
    return out


def policy_ladder_presets(root: Any | None = None) -> dict[str, PolicyLadderSpec]:
    if root is None:
        from pathlib import Path

        root = Path(__file__).resolve().parents[2]
    return load_policy_ladder_presets(root)


def __getattr__(name: str) -> dict[str, PolicyLadderSpec]:
    if name == "PRESETS":
        return policy_ladder_presets()
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")