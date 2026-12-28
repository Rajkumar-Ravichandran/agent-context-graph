import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_repository_has_no_github_actions_workflows() -> None:
    workflow_dir = ROOT / ".github" / "workflows"
    workflow_files = [
        *workflow_dir.glob("*.yml"),
        *workflow_dir.glob("*.yaml"),
    ]
    assert workflow_files == []


def test_active_docs_do_not_claim_that_hosted_checks_run() -> None:
    active_docs = [
        ROOT / "README.md",
        *(ROOT / "docs" / name for name in (
            "BENCH.md",
            "COMPARISON.md",
            "EMBEDDINGS.md",
            "EVAL_SPINE.md",
            "PLAN.md",
            "PRIMITIVES.md",
            "QUERY.md",
            "TRACE_BENCH.md",
        )),
    ]
    stale_claim = re.compile(
        r"\bCI\s+(?:runs|pins|enforces|compares|gates|via)\b|"
        r"\bCI-gated\b|\bCI job\b",
        re.IGNORECASE,
    )
    violations = [
        str(path.relative_to(ROOT))
        for path in active_docs
        if stale_claim.search(path.read_text(encoding="utf-8"))
    ]
    assert violations == []
