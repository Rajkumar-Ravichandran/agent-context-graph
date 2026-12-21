from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GOLDEN = ROOT / "examples" / "discover" / "summary-portfolio.json"


def test_props_supplied_embedding_recall_task_succeeds_in_golden() -> None:
    golden = json.loads(GOLDEN.read_text(encoding="utf-8"))
    by_name = {t["task_name"]: t for t in golden["task_results"]}
    emb = by_name["auth-middleware-props-supplied:context_recall_embedding"]
    assert emb["success"] is True
    assert emb["category_id"] == "agent-context-graph"