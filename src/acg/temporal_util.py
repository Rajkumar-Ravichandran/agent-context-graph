"""ISO timestamp comparisons for validity windows."""

from __future__ import annotations

from datetime import datetime
from typing import Any


def parse_ts(value: str) -> datetime:
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    return datetime.fromisoformat(value)


def node_valid_at(node: dict[str, Any], at_ts: str) -> bool:
    at = parse_ts(at_ts)
    vf = node.get("valid_from")
    vt = node.get("valid_to")
    if vf:
        if parse_ts(vf) > at:
            return False
    if vt:
        if parse_ts(vt) < at:
            return False
    return True