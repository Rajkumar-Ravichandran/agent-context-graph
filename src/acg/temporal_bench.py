"""Deterministic checks for temporal memory under synthetic retrieval noise."""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from .context import build_context
from .store import GraphStore

_SCENARIOS = 24
_VERSION_TIMES = (
    "2024-01-01T00:00:00Z",
    "2025-01-01T00:00:00Z",
    "2026-01-01T00:00:00Z",
)
_AS_OF_CASES = (
    ("2023-12-31T23:59:59Z", None, None),
    ("2024-06-01T00:00:00Z", "north", _VERSION_TIMES[1]),
    ("2025-01-01T00:00:00Z", "north", _VERSION_TIMES[1]),
    ("2025-01-01T00:00:01Z", "central", _VERSION_TIMES[2]),
    ("2026-01-01T00:00:00Z", "central", _VERSION_TIMES[2]),
    ("2026-01-01T00:00:01Z", "south", None),
    ("2027-06-01T00:00:00Z", "south", None),
)


def _snapshot(
    namespace: str,
    node_id: str,
    label: str,
    value: str,
    *,
    created_at: str,
    valid_to: str | None = None,
) -> dict[str, Any]:
    return {
        "namespace": namespace,
        "id": node_id,
        "kind": "memory",
        "label": label,
        "props": {"value": value},
        "valid_from": None,
        "valid_to": valid_to,
        "created_at": created_at,
    }


def _seed_scenario(store: GraphStore, index: int, *, noisy: bool) -> str:
    namespace = "tenant-a"
    node_id = f"memory:fact-{index:03d}"
    versions = (
        (f"Project {index} deploys in region north", "north"),
        (f"Project {index} deploys in region central", "central"),
        (f"Project {index} deploys in region south", "south"),
    )
    store.restore_node_snapshot(
        _snapshot(
            namespace,
            node_id,
            versions[-1][0],
            versions[-1][1],
            created_at=_VERSION_TIMES[0],
        )
    )
    for timestamp, (label, value) in zip(_VERSION_TIMES[1:], versions[:-1]):
        store.restore_revision_snapshot(
            {
                "namespace": namespace,
                "node_id": node_id,
                "kind": "memory",
                "label": label,
                "props": {"value": value},
                "valid_from": None,
                "valid_to": None,
                "revision_ts": timestamp,
            }
        )
    if noisy:
        for distractor in range(12):
            distractor_id = f"memory:noise-{index:03d}-{distractor:02d}"
            store.restore_node_snapshot(
                _snapshot(
                    namespace,
                    distractor_id,
                    f"Old draft: central region project {index} deploys in region west",
                    "stale",
                    created_at=_VERSION_TIMES[0],
                    valid_to=("2025-01-01T00:00:00Z" if distractor >= 6 else None),
                )
            )
    return node_id


def _as_of_metrics(store: GraphStore, node_id: str) -> tuple[int, int, int]:
    exact = 0
    provenance_correct = 0
    historical_cases = 0
    for timestamp, expected_value, expected_revision_ts in _AS_OF_CASES:
        node = store.get_node_as_of("tenant-a", node_id, timestamp)
        if expected_value is None:
            exact += int(node is None)
            continue
        correct = node is not None and node["props"].get("value") == expected_value
        exact += int(correct)
        if expected_revision_ts is not None:
            historical_cases += 1
            provenance_correct += int(
                correct and node.get("as_of_revision_ts") == expected_revision_ts
            )
    return exact, provenance_correct, historical_cases


def _context_result(
    store: GraphStore, index: int, *, deduplicate_exact: bool = False
) -> dict[str, Any]:
    context = build_context(
        store,
        namespace="tenant-a",
        task=f"project {index} deploys in region central",
        use_embedding=False,
        limit=5,
        at_ts="2025-06-01T00:00:00Z",
        deduplicate_exact=deduplicate_exact,
    )
    return context


def _context_rank(context: dict[str, Any], node_id: str) -> int:
    return next(
        (
            rank
            for rank, row in enumerate(context["nodes"], start=1)
            if row["node"]["id"] == node_id
        ),
        0,
    )


def _reciprocal_rank(rank: int) -> float:
    return 1.0 / rank if rank else 0.0


def run_temporal_memory_bench() -> dict[str, Any]:
    """Measure temporal lookup and top-five context ranking on synthetic facts.

    The command makes no model or network calls. It uses independent clean and
    noisy stores so that each case has a controlled 12-node distractor set.
    """
    with TemporaryDirectory(prefix="acg-temporal-bench-") as temp_dir:
        root = Path(temp_dir)
        exact_clean = exact_noisy = provenance = 0
        clean_rr = noisy_rr = 0.0
        clean_recall = noisy_recall = 0
        context_retained = 0
        active_distractor_scenarios = 0
        active_distractor_slots = 0
        expired_distractor_leaks = 0
        deduplicated_context_nodes = 0
        deduplicated_active_distractor_slots = 0
        duplicate_nodes_removed = 0

        for index in range(_SCENARIOS):
            clean = GraphStore(root / f"clean-{index}.db")
            noisy = GraphStore(root / f"noisy-{index}.db")
            clean.init_schema()
            noisy.init_schema()
            clean_id = _seed_scenario(clean, index, noisy=False)
            noisy_id = _seed_scenario(noisy, index, noisy=True)

            clean_exact, _, _ = _as_of_metrics(clean, clean_id)
            noisy_exact, noisy_provenance, _ = _as_of_metrics(noisy, noisy_id)
            exact_clean += clean_exact
            exact_noisy += noisy_exact
            provenance += noisy_provenance

            clean_context = _context_result(clean, index)
            noisy_context = _context_result(noisy, index)
            deduplicated_context = _context_result(
                noisy, index, deduplicate_exact=True
            )
            clean_rank = _context_rank(clean_context, clean_id)
            noisy_rank = _context_rank(noisy_context, noisy_id)
            clean_rr += _reciprocal_rank(clean_rank)
            noisy_rr += _reciprocal_rank(noisy_rank)
            clean_recall += int(clean_rank > 0)
            noisy_recall += int(noisy_rank > 0)
            context_retained += int(clean_rank > 0 and noisy_rank > 0)
            noisy_ids = [row["node"]["id"] for row in noisy_context["nodes"]]
            active_ids = {
                f"memory:noise-{index:03d}-{distractor:02d}" for distractor in range(6)
            }
            expired_ids = {
                f"memory:noise-{index:03d}-{distractor:02d}"
                for distractor in range(6, 12)
            }
            active_found = active_ids.intersection(noisy_ids)
            active_distractor_scenarios += int(bool(active_found))
            active_distractor_slots += len(active_found)
            expired_distractor_leaks += len(expired_ids.intersection(noisy_ids))
            deduplicated_ids = [
                row["node"]["id"] for row in deduplicated_context["nodes"]
            ]
            deduplicated_context_nodes += len(deduplicated_ids)
            deduplicated_active_distractor_slots += len(
                active_ids.intersection(deduplicated_ids)
            )
            duplicate_nodes_removed += len(
                deduplicated_context["deduplicated_node_ids"]
            )

    query_count = _SCENARIOS * len(_AS_OF_CASES)
    historical_count = _SCENARIOS * sum(
        expected_revision_ts is not None for _, _, expected_revision_ts in _AS_OF_CASES
    )
    return {
        "schema_version": 3,
        "benchmark": "temporal-memory-noise-v3",
        "synthetic_scenarios": _SCENARIOS,
        "distractors_per_scenario": 12,
        "active_distractors_per_scenario": 6,
        "expired_distractors_per_scenario": 6,
        "as_of_queries_per_scenario": len(_AS_OF_CASES),
        "context_cutoff": 5,
        "metrics": {
            "point_in_time_lookup_exact_match_clean": round(
                exact_clean / query_count, 6
            ),
            "point_in_time_lookup_exact_match_noisy_store": round(
                exact_noisy / query_count, 6
            ),
            "historical_revision_provenance_correctness": round(
                provenance / historical_count, 6
            ),
            "context_recall_at_5_clean": round(clean_recall / _SCENARIOS, 6),
            "context_recall_at_5_with_distractors": round(noisy_recall / _SCENARIOS, 6),
            "context_mrr_at_5_clean": round(clean_rr / _SCENARIOS, 6),
            "context_mrr_at_5_with_distractors": round(noisy_rr / _SCENARIOS, 6),
            "context_target_retention_at_5": round(context_retained / _SCENARIOS, 6),
            "active_distractor_context_rate_at_5": round(
                active_distractor_scenarios / _SCENARIOS, 6
            ),
            "active_distractor_slots_at_5": round(
                active_distractor_slots / (_SCENARIOS * 5), 6
            ),
            "active_distractor_slots_at_5_after_exact_deduplication": round(
                deduplicated_active_distractor_slots / (_SCENARIOS * 5), 6
            ),
            "context_nodes_returned_after_exact_deduplication": round(
                deduplicated_context_nodes / _SCENARIOS, 6
            ),
            "expired_distractor_leakage_rate_at_5": round(
                expired_distractor_leaks / (_SCENARIOS * 6), 6
            ),
        },
        "counts": {
            "as_of_queries": query_count,
            "historical_revision_provenance_cases": historical_count,
            "context_cases": _SCENARIOS,
            "active_distractor_candidates": _SCENARIOS * 6,
            "expired_distractor_candidates": _SCENARIOS * 6,
            "active_distractor_slots_returned": active_distractor_slots,
            "expired_distractor_nodes_returned": expired_distractor_leaks,
            "duplicate_memory_nodes_removed": duplicate_nodes_removed,
            "active_distractor_nodes_returned_after_exact_deduplication": (
                deduplicated_active_distractor_slots
            ),
        },
        "scope": (
            "Direct lookup uses known node IDs; context MRR measures ranked retrieval. "
            "Synthetic tasks only; not answer quality or production performance. "
            "Target recall and MRR can stay high while distractors occupy most context slots."
        ),
    }
