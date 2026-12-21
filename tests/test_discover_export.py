from __future__ import annotations

from pathlib import Path

from acg.discover_export import summary_from_sketch_db


def test_portable_discover_summary_passes(tmp_path: Path) -> None:
    payload = summary_from_sketch_db(tmp_path / "d.db")
    assert payload["schema_version"] == 1
    assert payload["acg_verified"] is True
    assert payload["summary"]["failed_tasks"] == 0
    assert len(payload["task_results"]) == payload["summary"]["total_tasks"]