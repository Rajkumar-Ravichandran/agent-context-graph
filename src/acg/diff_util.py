"""Small JSON prop diffs for event detail."""

from __future__ import annotations

from typing import Any


def prop_diff(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    added: dict[str, Any] = {}
    removed: dict[str, Any] = {}
    changed: dict[str, Any] = {}
    for key in set(before) | set(after):
        if key not in before:
            added[key] = after[key]
        elif key not in after:
            removed[key] = before[key]
        elif before[key] != after[key]:
            changed[key] = {"from": before[key], "to": after[key]}
    out: dict[str, Any] = {}
    if added:
        out["added"] = added
    if removed:
        out["removed"] = removed
    if changed:
        out["changed"] = changed
    return out