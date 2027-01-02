from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MCP_MD = ROOT / "docs" / "MCP.md"

# Each documented MCP tool must be referenced in at least one parity test module.
TOOL_TEST_FILES: dict[str, tuple[str, ...]] = {
    "contextgraph_search": ("tests/test_mcp_query_parity.py",),
    "contextgraph_traverse": ("tests/test_mcp_query_parity.py",),
    "contextgraph_get_node": ("tests/test_mcp_query_parity.py",),
    "contextgraph_context": ("tests/test_mcp_context_fusion.py",),
    "contextgraph_feedback": ("tests/test_mcp_context_fusion.py",),
    "contextgraph_history": ("tests/test_mcp_temporal.py",),
    "contextgraph_as_of": ("tests/test_mcp_temporal.py",),
    "contextgraph_temporal_summary": ("tests/test_mcp_temporal.py",),
    "contextgraph_need_graph_check": ("tests/test_need_graph_check.py",),
    "contextgraph_recall_check": ("tests/test_mcp_recall_check.py",),
    "contextgraph_ingest_batch": ("tests/test_mcp_ingest_batch.py",),
}


def test_mcp_md_tools_have_parity_tests() -> None:
    text = MCP_MD.read_text(encoding="utf-8")
    documented = set(re.findall(r"`(contextgraph_\w+)`", text))
    assert documented == set(TOOL_TEST_FILES), (documented, set(TOOL_TEST_FILES))
    missing_refs: list[str] = []
    for tool, rel_paths in TOOL_TEST_FILES.items():
        if not any(tool in (ROOT / rel).read_text(encoding="utf-8") for rel in rel_paths):
            missing_refs.append(tool)
    assert not missing_refs, missing_refs
