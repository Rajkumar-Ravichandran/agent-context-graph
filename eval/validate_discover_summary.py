#!/usr/bin/env python3
"""Validate portable discover JSON (schema_version 1) before TraceBench import."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


def validate(summary: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if summary.get("schema_version") != 1:
        errors.append("schema_version must be 1")
    for key in ("run_id", "graph_label"):
        if not isinstance(summary.get(key), str) or not str(summary.get(key)).strip():
            errors.append(f"{key} must be a non-empty string")
    if type(summary.get("acg_verified")) is not bool:
        errors.append("acg_verified must be boolean")
    sm = summary.get("summary")
    if not isinstance(sm, dict):
        errors.append("summary must be object")
    else:
        for k in ("total_tasks", "failed_tasks"):
            if type(sm.get(k)) is not int or sm[k] < 0:
                errors.append(f"summary.{k} must be non-negative int")
    tasks = summary.get("task_results")
    if not isinstance(tasks, list) or not tasks:
        errors.append("task_results must be non-empty array")
    elif isinstance(sm, dict) and len(tasks) != sm.get("total_tasks"):
        errors.append("task_results length must match summary.total_tasks")
    need = summary.get("need_graph")
    if need is not None:
        if not isinstance(need, dict):
            errors.append("need_graph must be object when present")
        else:
            for k in ("case_id", "required_evidence", "node_ids"):
                if k not in need:
                    errors.append(f"need_graph.{k} required")
    profiles = summary.get("fixture_need_graphs")
    if profiles is not None:
        if not isinstance(profiles, list):
            errors.append("fixture_need_graphs must be array when present")
        else:
            for index, block in enumerate(profiles, start=1):
                if not isinstance(block, dict):
                    errors.append(f"fixture_need_graphs[{index}] must be object")
                    continue
                for k in ("fixture_id", "case_id", "required_evidence", "node_ids"):
                    if k not in block:
                        errors.append(f"fixture_need_graphs[{index}].{k} required")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"status": "error", "error": str(exc)}), file=sys.stderr)
        return 2
    if not isinstance(data, dict):
        print(json.dumps({"status": "error", "error": "root must be object"}), file=sys.stderr)
        return 2
    errors = validate(data)
    if errors:
        print(json.dumps({"status": "error", "errors": errors}, indent=2), file=sys.stderr)
        return 1
    print(json.dumps({"status": "ok", "path": str(args.path)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())