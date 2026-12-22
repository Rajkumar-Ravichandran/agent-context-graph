"""Deterministic synthetic JSONL graphs for stress/recall benches."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class SyntheticBenchSpec:
    fixture_id: str
    namespace: str
    seed: int
    distractor_entities: int
    distractor_knowledge: int

    @property
    def node_count(self) -> int:
        return 5 + self.distractor_entities + self.distractor_knowledge

    @property
    def task(self) -> str:
        return "oncall service hub runbook policy trace"

    @property
    def gold_ids(self) -> list[str]:
        return [
            "entity:service-hub",
            "decision:policy",
            "trace:run-log",
            "doc:runbook",
            "memory:oncall",
        ]


def _slug(seed: int, label: str) -> str:
    digest = hashlib.sha256(f"{seed}:{label}".encode()).hexdigest()[:8]
    return digest


def generate_rows(spec: SyntheticBenchSpec) -> list[dict[str, Any]]:
    ns = spec.namespace
    rows: list[dict[str, Any]] = []
    rows.append({
        "record_type": "node",
        "id": "entity:service-hub",
        "kind": "entity",
        "label": "service hub API",
        "props": {"seed": spec.seed},
        "namespace": ns,
    })
    rows.append({
        "record_type": "node",
        "id": "memory:oncall",
        "kind": "memory",
        "label": "platform oncall rotation",
        "props": {},
        "namespace": ns,
    })
    rows.append({
        "record_type": "node",
        "id": "decision:policy",
        "kind": "decision",
        "label": "Hub error budget under 1%",
        "props": {"status": "active"},
        "namespace": ns,
        "valid_from": "2025-06-01T00:00:00Z",
    })
    rows.append({
        "record_type": "node",
        "id": "trace:run-log",
        "kind": "trace",
        "label": "hub deploy trace log",
        "props": {},
        "namespace": ns,
    })
    rows.append({
        "record_type": "node",
        "id": "doc:runbook",
        "kind": "doc",
        "label": "service hub oncall runbook",
        "props": {"path": "runbooks/hub.md"},
        "namespace": ns,
    })
    for index in range(spec.distractor_entities):
        node_id = f"entity:distractor-{index:03d}"
        rows.append({
            "record_type": "node",
            "id": node_id,
            "kind": "entity",
            "label": f"aux worker {index}",
            "props": {"tag": _slug(spec.seed, node_id)},
            "namespace": ns,
        })
    for index in range(spec.distractor_knowledge):
        node_id = f"knowledge:noise-{index:03d}"
        rows.append({
            "record_type": "node",
            "id": node_id,
            "kind": "knowledge",
            "label": f"policy note {index}",
            "props": {},
            "namespace": ns,
        })
    rows.append({
        "record_type": "edge",
        "id": "owns:hub",
        "src_id": "memory:oncall",
        "dst_id": "entity:service-hub",
        "rel_type": "OWNS",
        "namespace": ns,
    })
    rows.append({
        "record_type": "edge",
        "id": "doc:policy",
        "src_id": "doc:runbook",
        "dst_id": "decision:policy",
        "rel_type": "DOCUMENTS",
        "namespace": ns,
    })
    rows.append({
        "record_type": "edge",
        "id": "informed:policy",
        "src_id": "decision:policy",
        "dst_id": "trace:run-log",
        "rel_type": "INFORMED_BY",
        "namespace": ns,
    })
    if spec.distractor_entities > 0:
        rows.append({
            "record_type": "edge",
            "id": "calls:hub-first",
            "src_id": "entity:service-hub",
            "dst_id": "entity:distractor-000",
            "rel_type": "CALLS",
            "namespace": ns,
        })
    for index in range(1, spec.distractor_entities):
        rows.append({
            "record_type": "edge",
            "id": f"calls:chain-{index}",
            "src_id": f"entity:distractor-{index - 1:03d}",
            "dst_id": f"entity:distractor-{index:03d}",
            "rel_type": "CALLS",
            "namespace": ns,
        })
    return rows


def render_jsonl(rows: list[dict[str, Any]]) -> str:
    return "\n".join(json.dumps(row, sort_keys=True) for row in rows) + "\n"


def manifest_snippet(spec: SyntheticBenchSpec, *, path: str, tier: str = "default") -> dict[str, Any]:
    out: dict[str, Any] = {
        "id": spec.fixture_id,
        "path": path,
        "namespace": spec.namespace,
        "task": spec.task,
        "max_depth": 2,
        "gold_ids": spec.gold_ids,
        "synthetic": True,
        "seed": spec.seed,
    }
    if tier != "default":
        out["tier"] = tier
    return out


PRESETS: dict[str, SyntheticBenchSpec] = {
    "hub-40": SyntheticBenchSpec(
        fixture_id="synthetic-hub-40",
        namespace="synth",
        seed=40,
        distractor_entities=30,
        distractor_knowledge=5,
    ),
    "hub-60": SyntheticBenchSpec(
        fixture_id="synthetic-hub-60",
        namespace="synth",
        seed=60,
        distractor_entities=50,
        distractor_knowledge=5,
    ),
    "hub-80": SyntheticBenchSpec(
        fixture_id="synthetic-hub-80",
        namespace="synth",
        seed=80,
        distractor_entities=70,
        distractor_knowledge=5,
    ),
    "hub-100": SyntheticBenchSpec(
        fixture_id="synthetic-hub-100",
        namespace="synth",
        seed=100,
        distractor_entities=90,
        distractor_knowledge=5,
    ),
    "hub-120": SyntheticBenchSpec(
        fixture_id="synthetic-hub-120",
        namespace="synth",
        seed=120,
        distractor_entities=90,
        distractor_knowledge=15,
    ),
    "hub-140": SyntheticBenchSpec(
        fixture_id="synthetic-hub-140",
        namespace="synth",
        seed=140,
        distractor_entities=110,
        distractor_knowledge=15,
    ),
    "hub-160": SyntheticBenchSpec(
        fixture_id="synthetic-hub-160",
        namespace="synth",
        seed=160,
        distractor_entities=130,
        distractor_knowledge=15,
    ),
    "hub-180": SyntheticBenchSpec(
        fixture_id="synthetic-hub-180",
        namespace="synth",
        seed=180,
        distractor_entities=150,
        distractor_knowledge=15,
    ),
    "hub-200": SyntheticBenchSpec(
        fixture_id="synthetic-hub-200",
        namespace="synth",
        seed=200,
        distractor_entities=170,
        distractor_knowledge=15,
    ),
    "hub-220": SyntheticBenchSpec(
        fixture_id="synthetic-hub-220",
        namespace="synth",
        seed=220,
        distractor_entities=190,
        distractor_knowledge=15,
    ),
    "hub-240": SyntheticBenchSpec(
        fixture_id="synthetic-hub-240",
        namespace="synth",
        seed=240,
        distractor_entities=210,
        distractor_knowledge=15,
    ),
    "hub-260": SyntheticBenchSpec(
        fixture_id="synthetic-hub-260",
        namespace="synth",
        seed=260,
        distractor_entities=230,
        distractor_knowledge=15,
    ),
    "hub-280": SyntheticBenchSpec(
        fixture_id="synthetic-hub-280",
        namespace="synth",
        seed=280,
        distractor_entities=250,
        distractor_knowledge=15,
    ),
    "hub-300": SyntheticBenchSpec(
        fixture_id="synthetic-hub-300",
        namespace="synth",
        seed=300,
        distractor_entities=270,
        distractor_knowledge=15,
    ),
    "hub-320": SyntheticBenchSpec(
        fixture_id="synthetic-hub-320",
        namespace="synth",
        seed=320,
        distractor_entities=290,
        distractor_knowledge=15,
    ),
    "hub-340": SyntheticBenchSpec(
        fixture_id="synthetic-hub-340",
        namespace="synth",
        seed=340,
        distractor_entities=310,
        distractor_knowledge=15,
    ),
    "hub-360": SyntheticBenchSpec(
        fixture_id="synthetic-hub-360",
        namespace="synth",
        seed=360,
        distractor_entities=330,
        distractor_knowledge=15,
    ),
    "hub-380": SyntheticBenchSpec(
        fixture_id="synthetic-hub-380",
        namespace="synth",
        seed=380,
        distractor_entities=350,
        distractor_knowledge=15,
    ),
    "hub-400": SyntheticBenchSpec(
        fixture_id="synthetic-hub-400",
        namespace="synth",
        seed=400,
        distractor_entities=370,
        distractor_knowledge=15,
    ),
    "hub-420": SyntheticBenchSpec(
        fixture_id="synthetic-hub-420",
        namespace="synth",
        seed=420,
        distractor_entities=390,
        distractor_knowledge=15,
    ),
}