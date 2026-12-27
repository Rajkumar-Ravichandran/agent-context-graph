#!/usr/bin/env bash
# Build and check a wheel locally. No upload is performed.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
PYTHON="${PYTHON:-python3}"
"$PYTHON" -m build
twine check dist/*
"$PYTHON" -m pip install dist/*.whl --force-reinstall
acg recall-report --check >/dev/null
"$PYTHON" -m pytest -q tests/test_packaged_data.py tests/test_version_parity.py
