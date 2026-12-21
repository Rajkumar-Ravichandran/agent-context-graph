#!/usr/bin/env python3
"""Compare ACG portfolio task count to optional TraceBench/KGA sibling checkouts."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from acg.discover_export import summary_from_portfolio_db  # noqa: E402

GOLDEN = ROOT / "examples" / "discover" / "summary-portfolio.json"
RUN_ID = "acg-portfolio-v1"


def canonical_task_count() -> int:
    live = summary_from_portfolio_db(Path(tempfile.mkdtemp()) / "parity.db", run_id=RUN_ID)
    return int(live["summary"]["total_tasks"])


def _summary_tasks(path: Path) -> int | None:
    if not path.is_file():
        return None
    doc = json.loads(path.read_text(encoding="utf-8"))
    return int(doc.get("summary", {}).get("total_tasks", -1))


def _default_tracebench_summary() -> Path | None:
    env = os.environ.get("ACG_TRACE_BENCH_ROOT")
    if env:
        return Path(env) / "examples" / "acg" / "summary-portfolio.json"
    sibling = ROOT.parent / "TraceBench-sequence-benchmark-current"
    candidate = sibling / "examples" / "acg" / "summary-portfolio.json"
    return candidate if candidate.is_file() else None


def _default_kga_root() -> Path | None:
    env = os.environ.get("ACG_KGA_ROOT")
    if env:
        path = Path(env)
        return path if path.is_dir() else None
    sibling = ROOT.parent / "knowledge-graph-data-agent"
    script = sibling / "eval" / "build_acg_discover_summary.py"
    return sibling if script.is_file() else None


def _kga_portfolio_task_count(kga_root: Path, *, acg_root: Path) -> tuple[int | None, str | None]:
    kga_root = kga_root.resolve()
    script = kga_root / "eval" / "build_acg_discover_summary.py"
    if not script.is_file():
        return None, f"missing KGA builder {script}"
    out = Path(tempfile.mkdtemp()) / "kga-portfolio.json"
    env = os.environ.copy()
    env["ACG_REPO"] = str(acg_root.resolve())
    proc = subprocess.run(
        [
            sys.executable,
            str(script.resolve()),
            "--portfolio",
            "--out",
            str(out),
        ],
        cwd=kga_root,
        env=env,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        return None, (proc.stderr or proc.stdout or "KGA builder failed").strip()
    tasks = _summary_tasks(out)
    if tasks is None:
        return None, f"invalid summary written to {out}"
    return tasks, None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--tracebench-summary",
        type=Path,
        default=None,
        help="TraceBench examples/acg/summary-portfolio.json (default: env or sibling checkout)",
    )
    parser.add_argument(
        "--require-tracebench",
        action="store_true",
        help="fail when TraceBench summary path is missing (CI checkout workflows)",
    )
    parser.add_argument(
        "--kga-root",
        type=Path,
        default=None,
        help="knowledge-graph-data-agent checkout (default: env or sibling)",
    )
    parser.add_argument(
        "--require-kga",
        action="store_true",
        help="fail when KGA checkout missing or builder task count mismatches",
    )
    args = parser.parse_args()
    expected = canonical_task_count()
    errors: list[str] = []
    golden_tasks = _summary_tasks(GOLDEN)
    if golden_tasks is None:
        errors.append(f"missing golden {GOLDEN}")
    elif golden_tasks != expected:
        errors.append(f"golden total_tasks {golden_tasks} != canonical {expected}")
    tb_path = args.tracebench_summary or _default_tracebench_summary()
    tb_checked = False
    if args.require_tracebench and (tb_path is None or not tb_path.is_file()):
        errors.append(
            "TraceBench summary required but not found "
            "(set --tracebench-summary or ACG_TRACE_BENCH_ROOT)"
        )
    if tb_path is not None and tb_path.is_file():
        tb_tasks = _summary_tasks(tb_path)
        tb_checked = True
        if tb_tasks != expected:
            errors.append(f"TraceBench {tb_path}: total_tasks {tb_tasks} != {expected}")
        if GOLDEN.is_file():
            try:
                golden_doc = json.loads(GOLDEN.read_text(encoding="utf-8"))
                tb_doc = json.loads(tb_path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError) as exc:
                errors.append(f"TraceBench/golden JSON parse failed: {exc}")
            else:
                if tb_doc != golden_doc:
                    errors.append(
                        f"TraceBench {tb_path} must match ACG golden {GOLDEN} (full JSON parity)"
                    )
    kga_root = args.kga_root or _default_kga_root()
    kga_checked = False
    if args.require_kga and (kga_root is None or not kga_root.is_dir()):
        errors.append("KGA root required but not found (set --kga-root or ACG_KGA_ROOT)")
    elif kga_root is not None and kga_root.is_dir():
        kga_tasks, kga_err = _kga_portfolio_task_count(kga_root, acg_root=ROOT)
        kga_checked = kga_err is None
        if kga_err:
            errors.append(f"KGA: {kga_err}")
        elif kga_tasks != expected:
            errors.append(f"KGA builder total_tasks {kga_tasks} != {expected}")
    if errors:
        print(json.dumps({"status": "error", "expected": expected, "errors": errors}, indent=2), file=sys.stderr)
        return 1
    print(
        json.dumps(
            {
                "status": "ok",
                "expected_tasks": expected,
                "tracebench_checked": tb_checked,
                "tracebench_path": str(tb_path) if tb_checked else None,
                "kga_checked": kga_checked,
                "kga_path": str(kga_root) if kga_checked else None,
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())