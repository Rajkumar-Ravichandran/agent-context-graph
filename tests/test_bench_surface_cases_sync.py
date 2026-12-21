from __future__ import annotations

from bench_hybrid_cases import BENCH_HYBRID_FIXTURE_IDS, _HTTP_PORT_BY_FIXTURE
from bench_policy_cases import BENCH_POLICY_CASES


def test_bench_hybrid_fixture_ids_track_policy_cases() -> None:
    policy_ids = [str(case.values[0]) for case in BENCH_POLICY_CASES]
    assert BENCH_HYBRID_FIXTURE_IDS == policy_ids
    assert set(_HTTP_PORT_BY_FIXTURE) == set(policy_ids)