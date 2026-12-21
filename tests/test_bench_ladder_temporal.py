from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from acg.bench import load_manifest
from acg.discover_profiles import load_discover_profiles

ROOT = Path(__file__).resolve().parents[1]


def _expected_policy_fixture_count() -> int:
    manifest_ids = {f["id"] for f in load_manifest()["fixtures"]}
    profiles = load_discover_profiles()["profiles"]
    return sum(
        1
        for p in profiles
        if p["fixture_id"] in manifest_ids
        and str((p.get("need_graph") or {}).get("start_id", "")).startswith("decision:")
    )


def test_check_manifest_policy_temporal_py_exits_ok() -> None:
    expected = _expected_policy_fixture_count()
    proc = subprocess.run(
        [sys.executable, str(ROOT / "eval" / "check_manifest_policy_temporal.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["status"] == "ok"
    assert payload["policy_fixtures_checked"] == expected