#!/usr/bin/env python3
"""Bump agent-context-graph companion version lines in local github-portfolio hub files."""

from __future__ import annotations

import argparse
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACG_SLUG = "Rajkumar-Ravichandran/agent-context-graph"
VERSION_RE = re.compile(r'^version\s*=\s*"([^"]+)"', re.MULTILINE)
HUB_VERSION_RE = re.compile(r"\*\*v[\d.]+\*\*")


def _acg_version() -> str:
    text = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    match = VERSION_RE.search(text)
    if not match:
        raise SystemExit("sync_hub_companion_version: no version in pyproject.toml")
    return match.group(1)


def _hub_root(arg: str | None) -> Path:
    raw = arg or os.environ.get("GITHUB_PORTFOLIO_ROOT") or os.environ.get("HUB_ROOT")
    if not raw:
        raise SystemExit(
            "sync_hub_companion_version: set HUB_ROOT or pass --hub-root to github-portfolio/"
        )
    path = Path(raw).expanduser().resolve()
    if not path.is_dir():
        raise SystemExit(f"sync_hub_companion_version: not a directory: {path}")
    return path


def _bump_file(path: Path, version: str, *, dry_run: bool) -> bool:
    text = path.read_text(encoding="utf-8")
    changed = False
    lines: list[str] = []
    for line in text.splitlines(keepends=True):
        if ACG_SLUG in line and "**v" in line:
            target = f"**v{version}**"
            if target in line:
                lines.append(line)
                continue
            new_line, n = HUB_VERSION_RE.subn(target, line, count=1)
            if n:
                changed = True
                lines.append(new_line)
                continue
        lines.append(line)
    if not changed:
        return False
    if not dry_run:
        path.write_text("".join(lines), encoding="utf-8")
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--hub-root", help="Path to github-portfolio/ (or HUB_ROOT env)")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    version = _acg_version()
    hub = _hub_root(args.hub_root)
    targets = [hub / "PORTFOLIO_INDEX.md", hub / "EVAL_STACK.md"]
    any_changed = False
    for path in targets:
        if not path.is_file():
            raise SystemExit(f"sync_hub_companion_version: missing {path}")
        if _bump_file(path, version, dry_run=args.dry_run):
            any_changed = True
            action = "would update" if args.dry_run else "updated"
            print(f"sync_hub_companion_version: {action} {path.name} -> v{version}")
    if not any_changed:
        print(f"sync_hub_companion_version: hub already at v{version}")
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())