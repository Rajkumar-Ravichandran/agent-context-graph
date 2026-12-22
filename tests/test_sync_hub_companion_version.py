from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "sync_hub_companion_version.py"


def _run(hub_root: Path, *extra: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--hub-root", str(hub_root), *extra],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


def test_sync_hub_bumps_companion_version_lines(tmp_path: Path) -> None:
    link = "[agent-context-graph](https://github.com/Rajkumar-Ravichandran/agent-context-graph) **v0.3.1**"
    for name in ("PORTFOLIO_INDEX.md", "EVAL_STACK.md"):
        (tmp_path / name).write_text(f"Companion: {link}\n", encoding="utf-8")
    proc = _run(tmp_path)
    assert proc.returncode == 0, proc.stderr
    acg_version = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    import re

    match = re.search(r'^version\s*=\s*"([^"]+)"', acg_version, re.MULTILINE)
    assert match
    ver = match.group(1)
    for name in ("PORTFOLIO_INDEX.md", "EVAL_STACK.md"):
        text = (tmp_path / name).read_text(encoding="utf-8")
        assert f"**v{ver}**" in text
        assert "**v0.3.1**" not in text


def test_sync_hub_noop_when_already_current(tmp_path: Path) -> None:
    import re

    ver = re.search(
        r'^version\s*=\s*"([^"]+)"',
        (ROOT / "pyproject.toml").read_text(encoding="utf-8"),
        re.MULTILINE,
    ).group(1)  # type: ignore[union-attr]
    link = (
        f"[agent-context-graph](https://github.com/Rajkumar-Ravichandran/agent-context-graph) "
        f"**v{ver}**"
    )
    for name in ("PORTFOLIO_INDEX.md", "EVAL_STACK.md"):
        (tmp_path / name).write_text(link + "\n", encoding="utf-8")
    proc = _run(tmp_path)
    assert proc.returncode == 0
    assert "already at" in proc.stdout