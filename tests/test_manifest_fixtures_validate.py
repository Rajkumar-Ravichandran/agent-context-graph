from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _checker_module():
    path = ROOT / "eval" / "check_manifest_fixtures_validate.py"
    spec = importlib.util.spec_from_file_location("check_manifest_fixtures_validate", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_check_manifest_fixtures_validate_script_ok() -> None:
    proc = subprocess.run(
        [sys.executable, str(ROOT / "eval" / "check_manifest_fixtures_validate.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr


def test_manifest_gold_ids_must_exist_in_fixture_nodes() -> None:
    checker = _checker_module()
    from acg.bench import load_manifest

    checked, errors = checker.collect_fixture_validation_errors(load_manifest(), ROOT)
    assert not errors, errors
    assert len(checked) == 33


def test_gold_id_missing_is_reported(tmp_path: Path) -> None:
    checker = _checker_module()
    sketch = ROOT / "examples" / "sketch" / "nodes.jsonl"
    bad = tmp_path / "bad.jsonl"
    bad.write_text(sketch.read_text(encoding="utf-8"), encoding="utf-8")
    manifest = {
        "schema_version": 1,
        "fixtures": [
            {
                "id": "bad-gold",
                "path": bad.name,
                "namespace": "demo",
                "task": "x",
                "max_depth": 2,
                "gold_ids": ["node:does-not-exist"],
            }
        ],
    }
    checked, errors = checker.collect_fixture_validation_errors(manifest, tmp_path)
    assert not checked
    assert any("gold_ids missing" in e for e in errors)