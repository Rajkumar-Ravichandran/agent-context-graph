#!/usr/bin/env python3
"""Backward-compatible wrapper; use check_manifest_policy_temporal.py."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

_TARGET = Path(__file__).resolve().parent / "check_manifest_policy_temporal.py"

if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("check_manifest_policy_temporal", _TARGET)
    if spec is None or spec.loader is None:
        raise SystemExit("failed to load check_manifest_policy_temporal")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    raise SystemExit(mod.main())