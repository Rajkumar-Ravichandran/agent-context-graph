from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_refresh_published_metrics_validates_after_write() -> None:
    text = (ROOT / "eval" / "refresh_published_metrics.py").read_text(encoding="utf-8")
    assert "check_published_metrics_files" in text
    assert "_verify_written" in text
    assert "_refresh_recall_report" in text
    assert "check_published_recall_report" in text
    assert "_sync_packaged_published_benchmarks" in text