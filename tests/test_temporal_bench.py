from __future__ import annotations

from acg.temporal_bench import run_temporal_memory_bench


def test_temporal_memory_benchmark_is_deterministic_with_expected_metrics() -> None:
    first = run_temporal_memory_bench()
    second = run_temporal_memory_bench()

    assert first == second
    assert first["schema_version"] == 2
    assert first["benchmark"] == "temporal-memory-noise-v2"
    assert first["counts"]["as_of_queries"] == 168
    assert first["metrics"] == {
        "point_in_time_lookup_exact_match_clean": 1.0,
        "point_in_time_lookup_exact_match_noisy_store": 1.0,
        "historical_revision_provenance_correctness": 1.0,
        "context_recall_at_5_clean": 1.0,
        "context_recall_at_5_with_distractors": 1.0,
        "context_mrr_at_5_clean": 1.0,
        "context_mrr_at_5_with_distractors": 1.0,
        "context_target_retention_at_5": 1.0,
        "active_distractor_context_rate_at_5": 1.0,
        "active_distractor_slots_at_5": 0.8,
        "expired_distractor_leakage_rate_at_5": 0.0,
    }
    assert first["counts"]["active_distractor_candidates"] == 144
    assert first["counts"]["expired_distractor_candidates"] == 144
    assert first["counts"]["active_distractor_slots_returned"] == 96
    assert first["counts"]["expired_distractor_nodes_returned"] == 0
