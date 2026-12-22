from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "phase_f_plus_acceptance.sh"
CHECKLIST = ROOT / "scripts" / "tag_release_checklist.sh"


def test_phase_f_plus_acceptance_script_declares_gates() -> None:
    text = SCRIPT.read_text(encoding="utf-8")
    assert "test_need_graph_check" in text
    assert "test_http_recall_check" in text
    assert "test_mcp_recall_check" in text
    assert "check_policy_ladder_presets" in text
    assert "check_release_policy" in text
    assert "check_packaged_published_benchmarks" in text
    assert "acg recall-report --check" in text


def test_tag_release_checklist_runs_phase_f_plus_before_smoke() -> None:
    text = CHECKLIST.read_text(encoding="utf-8")
    lines = [line for line in text.splitlines() if line.strip().startswith("./scripts/")]
    scripts = [line for line in lines if "phase_f_plus_acceptance" in line or "ci_smoke" in line]
    assert len(scripts) == 2
    assert "phase_f_plus_acceptance" in scripts[0]
    assert "ci_smoke" in scripts[1]