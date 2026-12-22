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
            "props": {"scope": "production"},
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
            "dst_id": spec.primary_entity_id,
            "rel_type": "CALLS",
            "namespace": ns,
        },
    ]
    return rows


def render_jsonl(spec: PolicyLadderSpec) -> str:
    return "".join(json.dumps(row) + "\n" for row in generate_rows(spec))


PRESETS: dict[str, PolicyLadderSpec] = {
    "immutable-backup-ladder": PolicyLadderSpec(
        fixture_id="immutable-backup-ladder",
        namespace="immbak",
        task="regulated immutable backup oncall recovery audit trail",
        valid_from="2026-07-01T00:00:00Z",
        primary_entity_id="entity:backup-vault",
        primary_entity_label="Immutable enterprise backup vault",
        secondary_entity_id="entity:restore-orchestrator",
        secondary_entity_label="Disaster recovery restore orchestrator",
        portal_entity_id="entity:status-portal",
        portal_entity_label="Infrastructure status portal",
        audit_trace_id="trace:immutable-backup-2026-07",
        audit_trace_label="Immutable backup compliance audit July",
        policy_decision_id="decision:immutable-backup-policy",
        policy_decision_label=(
            "Enable object-lock immutability on production backups only after "
            "security review and retention attestation"
        ),
        banner_decision_id="decision:status-banner",
        banner_decision_label="Show maintenance banner on status portal",
        runbook_doc_id="doc:immutable-backup-runbook",
        runbook_doc_label="Immutable backup oncall runbook",
        runbook_path="docs/immutable-backup.md",
        portal_style_doc_id="doc:portal-style",
        memory_id="memory:immutable-backup-oncall",
        memory_label="Immutable backup oncall rotation",
        knowledge_id="knowledge:immutability-standards",
        knowledge_label="Enterprise backup immutability governance standards",
        informed_edge_id="informed:backup",
        runbook_edge_id="doc:backup",
        owns_edge_id="owns:vault",
        portal_doc_edge_id="doc:portal",
        secondary_calls_edge_id="restore:vault",
        distractor_trace_id="trace:portal-refresh",
        distractor_trace_label="status portal banner refresh trace",
        portal_style_doc_label="Status portal style guide",
    ),
    "privileged-session-ladder": PolicyLadderSpec(
        fixture_id="privileged-session-ladder",
        namespace="prvsess",
        task="privileged production session oncall audit trail",
        valid_from="2026-08-01T00:00:00Z",
        primary_entity_id="entity:production-bastion",
        primary_entity_label="Production privileged access bastion",
        secondary_entity_id="entity:session-recorder",
        secondary_entity_label="Privileged session recording gateway",
        portal_entity_id="entity:ops-dashboard",
        portal_entity_label="Operations team dashboard",
        audit_trace_id="trace:privileged-session-2026-08",
        audit_trace_label="Privileged session compliance audit August",
        policy_decision_id="decision:privileged-session-policy",
        policy_decision_label=(
            "Grant interactive production shell access only with MFA, ticket approval, "
            "and full session recording"
        ),
        banner_decision_id="decision:dashboard-banner",
        banner_decision_label="Show rotation banner on operations dashboard",
        runbook_doc_id="doc:privileged-session-runbook",
        runbook_doc_label="Privileged session oncall runbook",
        runbook_path="docs/privileged-session.md",
        portal_style_doc_id="doc:dashboard-style",
        memory_id="memory:privileged-session-oncall",
        memory_label="Privileged access oncall rotation",
        knowledge_id="knowledge:pam-standards",
        knowledge_label="Enterprise privileged access management standards",
        informed_edge_id="informed:session",
        runbook_edge_id="doc:session",
        owns_edge_id="owns:bastion",
        portal_doc_edge_id="doc:dashboard",
        secondary_calls_edge_id="record:bastion",
        distractor_trace_id="trace:dashboard-refresh",
        distractor_trace_label="operations dashboard widget refresh trace",
        portal_style_doc_label="Operations dashboard style guide",
    ),
    "audit-export-ladder": PolicyLadderSpec(
        fixture_id="audit-export-ladder",
        namespace="audexp",
        task="regulated audit log export oncall audit trail",
        valid_from="2026-06-01T00:00:00Z",
        primary_entity_id="entity:compliance-archive",
        primary_entity_label="Regulated compliance archive API",
        secondary_entity_id="entity:siem-gateway",
        secondary_entity_label="Central SIEM ingestion gateway",
        portal_entity_id="entity:legal-portal",
        portal_entity_label="Legal team request portal",
        audit_trace_id="trace:audit-export-2026-06",
        audit_trace_label="Regulated audit log export compliance review June",
        policy_decision_id="decision:audit-export-policy",
        policy_decision_label=(
            "Export production audit logs externally only after legal counsel approval "
            "and redaction checklist"
        ),
        banner_decision_id="decision:legal-banner",
        banner_decision_label="Show policy update banner on legal portal",
        runbook_doc_id="doc:audit-export-runbook",
        runbook_doc_label="Audit log export oncall runbook",
        runbook_path="docs/audit-export.md",
        portal_style_doc_id="doc:legal-style",
        memory_id="memory:audit-export-oncall",
        memory_label="Audit export oncall rotation",
        knowledge_id="knowledge:audit-export-standards",
        knowledge_label="Enterprise regulated audit export standards",
        informed_edge_id="informed:export",
        runbook_edge_id="doc:export",
        owns_edge_id="owns:archive",
        portal_doc_edge_id="doc:legal",
        secondary_calls_edge_id="ingests:siem",
        distractor_trace_id="trace:legal-refresh",
        distractor_trace_label="legal portal intake form refresh trace",
        portal_style_doc_label="Legal portal style guide",
    ),
}