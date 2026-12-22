"""Shared bench fixtures with decision policies (valid_from) for HTTP/MCP temporal gates."""

from __future__ import annotations

import pytest

BENCH_POLICY_CASES = [
    pytest.param(
        "model-governance-ladder",
        "decision:model-approval-policy",
        "2025-06-15T00:00:00Z",
        "2025-06-14T23:59:59Z",
        18830,
        id="model-governance-ladder",
    ),
    pytest.param(
        "api-deprecation-ladder",
        "decision:api-sunset-policy",
        "2025-07-01T00:00:00Z",
        "2025-06-30T23:59:59Z",
        18840,
        id="api-deprecation-ladder",
    ),
    pytest.param(
        "identity-federation-ladder",
        "decision:identity-federation-policy",
        "2025-08-01T00:00:00Z",
        "2025-07-31T23:59:59Z",
        18860,
        id="identity-federation-ladder",
    ),
    pytest.param(
        "data-retention-ladder",
        "decision:data-retention-policy",
        "2025-09-01T00:00:00Z",
        "2025-08-31T23:59:59Z",
        18870,
        id="data-retention-ladder",
    ),
    pytest.param(
        "encryption-key-ladder",
        "decision:encryption-key-policy",
        "2025-10-01T00:00:00Z",
        "2025-09-30T23:59:59Z",
        18880,
        id="encryption-key-ladder",
    ),
    pytest.param(
        "network-segmentation-ladder",
        "decision:network-segmentation-policy",
        "2025-11-01T00:00:00Z",
        "2025-10-31T23:59:59Z",
        18890,
        id="network-segmentation-ladder",
    ),
    pytest.param(
        "container-image-ladder",
        "decision:container-image-policy",
        "2025-12-01T00:00:00Z",
        "2025-11-30T23:59:59Z",
        18900,
        id="container-image-ladder",
    ),
    pytest.param(
        "finops-budget-ladder",
        "decision:finops-budget-policy",
        "2026-01-01T00:00:00Z",
        "2025-12-31T23:59:59Z",
        18910,
        id="finops-budget-ladder",
    ),
]