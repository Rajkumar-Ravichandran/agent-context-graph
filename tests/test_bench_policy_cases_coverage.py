from __future__ import annotations

import json
from pathlib import Path

from acg.bench import load_manifest
from acg.discover_profiles import load_discover_profiles

from bench_policy_cases import BENCH_POLICY_CASES

ROOT = Path(__file__).resolve().parents[1]


def _policy_valid_from(fixture_id: str, policy_id: str) -> str | None:
    for row in load_manifest()["fixtures"]:
        if row["id"] != fixture_id:
            continue
        jsonl = ROOT / row["path"]
        for line in jsonl.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            node = json.loads(line)
            if node.get("record_type") == "node" and node.get("id") == policy_id:
                vf = node.get("valid_from")
                return str(vf) if vf else None
    return None


def test_bench_policy_cases_align_with_discover_and_jsonl() -> None:
    profiles = {p["fixture_id"]: p for p in load_discover_profiles()["profiles"]}
    for case in BENCH_POLICY_CASES:
        fixture_id = case.values[0]
        policy_id = case.values[1]
        valid_from = case.values[2]
        profile = profiles[fixture_id]
        start_id = profile["need_graph"]["start_id"]
        assert start_id == policy_id
        vf = _policy_valid_from(fixture_id, policy_id)
        assert vf == valid_from