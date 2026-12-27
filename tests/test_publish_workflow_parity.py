from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WHEEL_SMOKE = ROOT / "scripts/build_wheel_smoke.sh"


def test_local_wheel_smoke_covers_package_checks() -> None:
    smoke = WHEEL_SMOKE.read_text(encoding="utf-8")
    shared = (
        "twine check",
        "pip install dist/*.whl --force-reinstall",
        "acg recall-report --check",
        "tests/test_packaged_data.py",
        "tests/test_version_parity.py",
    )
    for needle in shared:
        assert needle in smoke, needle
    assert "-m build" in smoke
