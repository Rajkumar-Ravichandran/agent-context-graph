"""Default-tier bench fixtures for hybrid build_context surface parity (synced with bench_policy_cases)."""

from __future__ import annotations

import pytest

from bench_policy_cases import BENCH_POLICY_CASES

_HTTP_PORT_BY_FIXTURE: dict[str, int] = {
    "model-governance-ladder": 18850,
    "api-deprecation-ladder": 18851,
    "identity-federation-ladder": 18852,
    "data-retention-ladder": 18853,
    "encryption-key-ladder": 18854,
    "network-segmentation-ladder": 18855,
    "container-image-ladder": 18856,
    "finops-budget-ladder": 18857,
    "certificate-lifecycle-ladder": 18858,
    "webhook-signing-ladder": 18859,
    "break-glass-ladder": 18950,
    "sandbox-egress-ladder": 18952,
    "audit-export-ladder": 19050,
    "immutable-backup-ladder": 19150,
    "privileged-session-ladder": 19250,
}

BENCH_HYBRID_FIXTURE_IDS = [str(case.values[0]) for case in BENCH_POLICY_CASES]

BENCH_HYBRID_HTTP_CASES = [
    pytest.param(fixture_id, _HTTP_PORT_BY_FIXTURE[fixture_id], id=fixture_id)
    for fixture_id in BENCH_HYBRID_FIXTURE_IDS
]