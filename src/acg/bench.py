"""Local benchmark helpers (deterministic)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Iterator

from .context import build_context
from .ingest import ingest_jsonl
from .store import GraphStore

def _manifest_path() -> Path:
    root = Path(__file__).resolve().parents[2]
    for candidate in (
        root / "data" / "benchmarks" / "manifest.json",
        Path(__file__).resolve().parent / "benchmark_manifest.json",
    ):
        if candidate.is_file():
            return candidate
    raise FileNotFoundError("benchmark manifest not found")

# Legacy constants for tests importing directly
SKETCH_GOLD_IDS = frozenset({
    "function:auth-middleware",
    "service:checkout-api",
    "team:payments",
})
DECISION_CHAIN_GOLD = frozenset({
    "decision:rollback-threshold",
    "doc:runbook-oncall",
    "entity:api-gateway",
})

DEFAULT_CONTEXT_BUDGETS = (512, 1024, 2048, 4096)


def load_manifest() -> dict[str, Any]:
    data = json.loads(_manifest_path().read_text(encoding="utf-8"))
    if data.get("schema_version") != 1:
        raise ValueError("benchmark manifest schema_version must be 1")
    return data


def fixture_jsonl_path(fixture: dict[str, Any], root: Path | None = None) -> Path:
    base = root if root is not None else Path(__file__).resolve().parents[2]
    return base / fixture["path"]


def node_ids_in_fixture_jsonl(path: Path) -> frozenset[str]:
    ids: set[str] = set()
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        row = json.loads(line)
        if row.get("record_type", "node") == "edge":
            continue
        node_id = row.get("id")
        if isinstance(node_id, str):
            ids.add(node_id)
    return frozenset(ids)


def iter_manifest_fixtures(
    manifest: dict[str, Any] | None = None,
    *,
    include_scale: bool = False,
    include_props_embedding: bool = False,
) -> Iterator[dict[str, Any]]:
    data = manifest or load_manifest()
    for fixture in data["fixtures"]:
        tier = fixture.get("tier")
        if tier == "scale" and not include_scale:
            continue
        if tier == "props_embedding" and not include_props_embedding:
            continue
        yield fixture


def include_scale_from_env() -> bool:
    return os.environ.get("ACG_BENCH_INCLUDE_SCALE") == "1"


def include_props_embedding_from_env() -> bool:
    return os.environ.get("ACG_BENCH_INCLUDE_PROPS_EMBEDDING") == "1"


def sketch_recall_metrics(
    store: GraphStore,
    *,
    namespace: str = "demo",
    task: str = "payments auth middleware",
    max_depth: int = 2,
    use_embedding: bool = False,
    gold_ids: frozenset[str] | None = None,
) -> dict[str, Any]:
    payload = build_context(
        store,
        namespace=namespace,
        task=task,
        max_depth=max_depth,
        use_embedding=use_embedding,
    )
    found = {row["node"]["id"] for row in payload["nodes"]}
    if gold_ids is None:
        gold_ids = DECISION_CHAIN_GOLD if namespace == "bench" else SKETCH_GOLD_IDS
    hit = found & gold_ids
    recall = len(hit) / len(gold_ids) if gold_ids else 0.0
    return {
        "benchmark": "acg-sketch-context-recall",
        "task": task,
        "max_depth": max_depth,
        "use_embedding": use_embedding,
        "gold_count": len(gold_ids),
        "hits": sorted(hit),
        "misses": sorted(gold_ids - hit),
        "recall_at_gold": round(recall, 4),
        "node_count": len(payload["nodes"]),
    }


def run_fixture(
    fixture: dict[str, Any],
    *,
    db: Path,
    use_embedding: bool = False,
) -> dict[str, Any]:
    root = Path(__file__).resolve().parents[2]
    provider_id = fixture.get("embedding_provider") if use_embedding else None
    old_provider = os.environ.get("ACG_EMBEDDING_PROVIDER")
    if provider_id:
        os.environ["ACG_EMBEDDING_PROVIDER"] = str(provider_id)
    store = GraphStore(db)
    store.init_schema()
    try:
        ingest_jsonl(
            store,
            root / fixture["path"],
            namespace=fixture["namespace"],
            strict_edges=True,
            per_line_namespace=bool(fixture.get("multi_namespace")),
        )
        return sketch_recall_metrics(
            store,
            namespace=fixture["namespace"],
            task=fixture["task"],
            max_depth=int(fixture.get("max_depth", 2)),
            use_embedding=use_embedding,
            gold_ids=frozenset(fixture["gold_ids"]),
        )
    finally:
        if provider_id:
            if old_provider is None:
                os.environ.pop("ACG_EMBEDDING_PROVIDER", None)
            else:
                os.environ["ACG_EMBEDDING_PROVIDER"] = old_provider


def run_all_fixtures_bench(
    *,
    include_scale: bool | None = None,
    include_props_embedding: bool | None = None,
) -> dict[str, Any]:
    import tempfile

    manifest = load_manifest()
    if include_scale is None:
        include_scale = include_scale_from_env()
    if include_props_embedding is None:
        include_props_embedding = include_props_embedding_from_env()
    min_recall = float(manifest["min_recall_at_gold"])
    results: dict[str, Any] = {}
    for fixture in iter_manifest_fixtures(
        manifest,
        include_scale=include_scale,
        include_props_embedding=include_props_embedding,
    ):
        db = Path(tempfile.mkdtemp()) / f"{fixture['id']}.db"
        metrics = run_fixture(fixture, db=db, use_embedding=False)
        if metrics["recall_at_gold"] < min_recall:
            raise ValueError(
                f"fixture {fixture['id']!r} recall {metrics['recall_at_gold']} < {min_recall}"
            )
        results[fixture["id"]] = metrics
    return {"min_recall_at_gold": min_recall, "fixtures": results}


def run_all_fixtures_embedding_bench(
    *,
    include_scale: bool | None = None,
    include_props_embedding: bool | None = None,
) -> dict[str, Any]:
    import tempfile

    manifest = load_manifest()
    if include_scale is None:
        include_scale = include_scale_from_env()
    if include_props_embedding is None:
        include_props_embedding = include_props_embedding_from_env()
    min_recall = float(manifest["min_recall_at_gold"])
    results: dict[str, Any] = {}
    for fixture in iter_manifest_fixtures(
        manifest,
        include_scale=include_scale,
        include_props_embedding=include_props_embedding,
    ):
        db = Path(tempfile.mkdtemp()) / f"{fixture['id']}-emb.db"
        metrics = run_fixture(fixture, db=db, use_embedding=True)
        if metrics["recall_at_gold"] < min_recall:
            raise ValueError(
                f"fixture {fixture['id']!r} embedding recall "
                f"{metrics['recall_at_gold']} < {min_recall}"
            )
        results[fixture["id"]] = metrics
    return {"min_recall_at_gold": min_recall, "fixtures": results}


def run_context_budget_bench(
    budgets: list[int] | tuple[int, ...] = DEFAULT_CONTEXT_BUDGETS,
    *,
    include_scale: bool = False,
) -> dict[str, Any]:
    """Measure gold-evidence recall as deterministic context byte budgets change."""
    if not isinstance(budgets, (list, tuple)) or not budgets:
        raise ValueError("context budgets must be a non-empty list of positive integers")
    if any(
        isinstance(budget, bool) or not isinstance(budget, int) or budget < 1
        for budget in budgets
    ):
        raise ValueError("context budgets must be positive integers")
    if len(set(budgets)) != len(budgets):
        raise ValueError("context budgets must be unique")

    selected_budgets = sorted(budgets)
    root = Path(__file__).resolve().parents[2]
    fixture_results: dict[str, dict[str, dict[str, Any]]] = {}
    macro_recall: dict[str, float] = {}
    mean_serialized_bytes: dict[str, float] = {}
    mean_node_count: dict[str, float] = {}
    fixtures = list(iter_manifest_fixtures(include_scale=include_scale))

    import tempfile

    for fixture in fixtures:
        with tempfile.TemporaryDirectory() as temporary:
            store = GraphStore(Path(temporary) / f"{fixture['id']}.db")
            store.init_schema()
            ingest_jsonl(
                store,
                root / fixture["path"],
                namespace=fixture["namespace"],
                strict_edges=True,
                per_line_namespace=bool(fixture.get("multi_namespace")),
            )
            gold_ids = set(fixture["gold_ids"])
            if not gold_ids:
                raise ValueError(f"fixture {fixture['id']!r} has no gold evidence IDs")
            fixture_results[fixture["id"]] = {}
            for budget in selected_budgets:
                try:
                    payload = build_context(
                        store,
                        namespace=fixture["namespace"],
                        task=fixture["task"],
                        max_depth=int(fixture.get("max_depth", 2)),
                        max_context_bytes=budget,
                    )
                except ValueError as exc:
                    raise ValueError(
                        f"fixture {fixture['id']!r} cannot fit context budget "
                        f"{budget}: {exc}"
                    ) from exc
                found = {row["node"]["id"] for row in payload["nodes"]}
                hits = sorted(found & gold_ids)
                key = str(budget)
                fixture_results[fixture["id"]][key] = {
                    "max_bytes": budget,
                    "serialized_bytes": payload["context_budget"]["serialized_bytes"],
                    "gold_count": len(gold_ids),
                    "hits": hits,
                    "misses": sorted(gold_ids - found),
                    "recall_at_gold": round(len(hits) / len(gold_ids), 4),
                    "node_count": len(payload["nodes"]),
                }

    for budget in selected_budgets:
        key = str(budget)
        rows = [fixture_rows[key] for fixture_rows in fixture_results.values()]
        macro_recall[key] = round(
            sum(row["recall_at_gold"] for row in rows) / len(rows), 4
        )
        mean_serialized_bytes[key] = round(
            sum(row["serialized_bytes"] for row in rows) / len(rows), 1
        )
        mean_node_count[key] = round(
            sum(row["node_count"] for row in rows) / len(rows), 2
        )

    return {
        "benchmark": "acg-context-budget-recall",
        "mode": "deterministic FTS and graph retrieval, no model calls",
        "scope": "gold-evidence recall only, not generated answer quality",
        "budgets": selected_budgets,
        "fixture_count": len(fixtures),
        "macro_recall_at_gold": macro_recall,
        "mean_serialized_bytes": mean_serialized_bytes,
        "mean_node_count": mean_node_count,
        "fixtures": fixture_results,
    }


def run_sketch_bench(db: Path | None = None) -> dict[str, Any]:
    import tempfile

    manifest = load_manifest()
    sketch = manifest["fixtures"][0]
    path = db or Path(tempfile.mkdtemp()) / "bench.db"
    fts = run_fixture(sketch, db=path, use_embedding=False)
    emb = run_fixture(sketch, db=path, use_embedding=True)
    return {"fts_graph": fts, "with_embedding": emb}
