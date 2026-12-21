"""Discover export profiles (bench fixtures + need-graph anchors)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _profiles_path() -> Path:
    root = Path(__file__).resolve().parents[2]
    candidate = root / "data" / "discover" / "profiles.json"
    if candidate.is_file():
        return candidate
    packaged = Path(__file__).resolve().parent / "discover_profiles.json"
    if packaged.is_file():
        return packaged
    raise FileNotFoundError("discover profiles.json not found")


def load_discover_profiles() -> dict[str, Any]:
    data = json.loads(_profiles_path().read_text(encoding="utf-8"))
    if data.get("schema_version") != 1:
        raise ValueError("discover profiles schema_version must be 1")
    if not isinstance(data.get("profiles"), list) or not data["profiles"]:
        raise ValueError("discover profiles must be a non-empty array")
    return data


def fixture_for_profile(manifest: dict[str, Any], fixture_id: str) -> dict[str, Any]:
    for row in manifest["fixtures"]:
        if row.get("id") == fixture_id:
            return row
    raise KeyError(f"benchmark fixture {fixture_id!r} not in manifest")