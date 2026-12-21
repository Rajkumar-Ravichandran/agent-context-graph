from __future__ import annotations

import re
from pathlib import Path

from acg.discover_profiles import load_discover_profiles

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"


def test_readme_feature_map_portfolio_counts_match_discover_profiles() -> None:
    profiles = load_discover_profiles()["profiles"]
    expected_tasks = len(profiles) * 3
    text = README.read_text(encoding="utf-8")
    task_match = re.search(r"\*\*(\d+)-task\*\*", text)
    profile_match = re.search(r"\((\d+) profiles:", text)
    assert task_match, "README missing **N-task** portfolio count"
    assert profile_match, "README missing (N profiles: ...) count"
    assert int(task_match.group(1)) == expected_tasks
    assert int(profile_match.group(1)) == len(profiles)