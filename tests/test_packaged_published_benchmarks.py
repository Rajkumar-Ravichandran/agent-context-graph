from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_packaged_published_benchmarks_match_repo() -> None:
    proc = subprocess.run(
        [sys.executable, str(ROOT / "eval" / "check_packaged_published_benchmarks.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr


def test_recall_check_uses_packaged_metrics_without_repo_data_dir(
    tmp_path: Path, monkeypatch,
) -> None:
    """When data/benchmarks is absent at package_root, fall back to published_benchmarks/."""
    import acg.recall_report as recall_report

    monkeypatch.setattr(recall_report, "package_root", lambda: tmp_path)
    payload = recall_report.check_published_recall_payload()
    assert payload["recall_ok"] is True
    assert payload["default_fixture_count"] >= 31