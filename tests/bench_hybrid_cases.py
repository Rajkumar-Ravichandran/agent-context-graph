"""Default-tier bench fixtures for hybrid build_context surface parity."""

from __future__ import annotations

import pytest

BENCH_HYBRID_FIXTURE_IDS = [
    "model-governance-ladder",
    "api-deprecation-ladder",
]

BENCH_HYBRID_HTTP_CASES = [
    pytest.param("model-governance-ladder", 18850, id="model-governance-ladder"),
    pytest.param("api-deprecation-ladder", 18851, id="api-deprecation-ladder"),
]