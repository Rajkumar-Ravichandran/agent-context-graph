#!/usr/bin/env python3
"""Fail if tracked docs/sources mention forbidden vendor product names."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / "data" / "policy" / "forbidden_terms.txt"
SKIP_DIRS = {".git", ".venv", "__pycache__", "node_modules", ".pytest_cache"}
TEXT_SUFFIXES = {".md", ".py", ".json", ".jsonl", ".yaml", ".yml", ".toml", ".txt", ".rst"}


def _terms() -> list[str]:
    lines = POLICY.read_text(encoding="utf-8").splitlines()
    return [line.strip() for line in lines if line.strip() and not line.strip().startswith("#")]


def _scan() -> list[dict[str, str]]:
    terms = _terms()
    hits: list[dict[str, str]] = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        if path == POLICY or "forbidden_terms" in path.name:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        lower = text.lower()
        for term in terms:
            if term.lower() in lower:
                hits.append({"path": str(path.relative_to(ROOT)), "term": term})
    return hits


def main() -> int:
    if not POLICY.is_file():
        print(json.dumps({"status": "error", "error": "missing policy file"}), file=sys.stderr)
        return 2
    hits = _scan()
    if hits:
        print(json.dumps({"status": "error", "hits": hits}, indent=2), file=sys.stderr)
        return 1
    print(json.dumps({"status": "ok", "terms_checked": len(_terms())}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())