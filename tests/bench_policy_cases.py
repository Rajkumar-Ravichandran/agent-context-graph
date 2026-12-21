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
]