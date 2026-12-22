from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from acg.policy_ladder import PRESETS, generate_rows

ROOT = Path(__file__).resolve().parents[1]


def test_policy_ladder_presets_match_jsonl() -> None:
    for fid, spec in PRESETS.items():
        path = ROOT / "examples" / "benchmark" / f"{fid}.jsonl"
        rows = [
            json.loads(line)
            for line in path.read_text(encoding="utf-8").strip().splitlines()
            if line.strip()
        ]
        assert rows == generate_rows(spec)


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
    assert payload["policy_ladder_presets"] == len(PRESETS)