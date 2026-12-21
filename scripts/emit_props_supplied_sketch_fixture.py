#!/usr/bin/env python3
"""Emit auth-middleware JSONL with props._acg_embedding vectors (acg-hash-v1 deterministic)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from acg.embedding_providers import get_provider  # noqa: E402

SKETCH = ROOT / "examples" / "sketch" / "nodes.jsonl"
OUT = ROOT / "examples" / "benchmark" / "auth-middleware-props-supplied.jsonl"


def main() -> int:
    provider = get_provider("acg-hash-v1")
    rows: list[dict] = []
    for line in SKETCH.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if row.get("record_type") == "node":
            vec = provider.embed_node(row)
            props = dict(row.get("props") or {})
            props["_acg_embedding"] = {"vector": vec, "model": "props-bench-v1"}
            row["props"] = props
        rows.append(row)
    OUT.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    print(OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())