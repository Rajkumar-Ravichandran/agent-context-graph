from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from acg.policy_ladder import generate_rows, policy_ladder_presets

ROOT = Path(__file__).resolve().parents[1]


def test_policy_ladder_presets_match_jsonl() -> None:
    presets = policy_ladder_presets(ROOT)
    for fid, spec in presets.items():
        path = ROOT / "examples" / "benchmark" / f"{fid}.jsonl"
        rows = [
            json.loads(line)
            for line in path.read_text(encoding="utf-8").strip().splitlines()
            if line.strip()
        ]
        key = lambda r: (str(r.get("record_type")), str(r.get("id", "")))  # noqa: E731
        assert sorted(rows, key=key) == sorted(generate_rows(spec), key=key)


def test_check_policy_ladder_presets_script_ok() -> None:
    proc = subprocess.run(
        [sys.executable, str(ROOT / "eval" / "check_policy_ladder_presets.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, proc.stderr
    payload = json.loads(proc.stdout)
    assert payload["status"] == "ok"
    assert payload["policy_ladder_presets"] == len(policy_ladder_presets(ROOT))
    assert payload["unregistered_policy_ladders"] == 0