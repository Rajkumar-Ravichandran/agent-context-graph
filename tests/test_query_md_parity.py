from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
QUERY = ROOT / "docs" / "QUERY.md"
MCP = ROOT / "docs" / "MCP.md"


def test_query_md_documents_hybrid_surfaces() -> None:
    text = QUERY.read_text(encoding="utf-8")
    assert "--hybrid-embedding" in text
    assert "hybrid_embedding=true" in text
    assert "contextgraph_context" in text
    assert re.search(r"combined\s*=", text)
    assert "/v1/history" in text
    assert "/v1/as-of" in text
    assert "/v1/temporal-summary" in text
    assert "contextgraph_history" in text
    assert "contextgraph_temporal_summary" in text
    assert "acg recall-report" in text
    assert "/v1/recall/check" in text
    assert "contextgraph_recall_check" in text
    assert "acg need-graph check" in text
    assert "/v1/need-graph/check" in text


def test_point_in_time_context_is_documented_for_mcp() -> None:
    text = MCP.read_text(encoding="utf-8")
    assert "`at_ts`" in text
    assert "searches node revisions" in text
