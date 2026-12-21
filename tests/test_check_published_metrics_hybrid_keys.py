from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_published_metrics_checker_rejects_hybrid_key_mismatch(tmp_path: Path) -> None:
    doc = {
        "schema_version": 1,
        "min_recall_at_gold": 0.66,
        "fixtures": {"a": {"recall_at_gold": 1.0}},
        "fixtures_hybrid_embedding": {
            "b": {"recall_at_gold": 1.0, "use_embedding": True},
        },
    }
    path = tmp_path / "metrics.json"
    path.write_text(json.dumps(doc), encoding="utf-8")
    proc = subprocess.run(
        [sys.executable, str(ROOT / "eval" / "check_published_metrics_files.py"), str(path)],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 1
    assert "fixtures keys" in proc.stderr