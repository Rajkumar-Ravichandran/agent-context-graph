from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLISH_YML = ROOT / ".github/workflows/publish.yml"
WHEEL_SMOKE = ROOT / "scripts/build_wheel_smoke.sh"


def test_publish_workflow_matches_build_wheel_smoke_gates() -> None:
    yml = PUBLISH_YML.read_text(encoding="utf-8")
    smoke = WHEEL_SMOKE.read_text(encoding="utf-8")
    shared = (
        "twine check",
        "pip install dist/*.whl --force-reinstall",
        "acg recall-report --check",
        "tests/test_packaged_data.py",
        "tests/test_version_parity.py",
    )
    for needle in shared:
        assert needle in yml, needle
        assert needle in smoke, needle
    assert "python -m build" in yml
    assert "-m build" in smoke