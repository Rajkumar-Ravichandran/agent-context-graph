"""Conservative, evidence-linked test candidate reports for Python changes."""

from __future__ import annotations

import os
import subprocess
from collections import defaultdict, deque
from pathlib import Path, PurePosixPath
from typing import Any

from .source_scan import scan_python_sources
from .source_scan_js import (
    SOURCE_EXTENSIONS,
    SourceParserUnavailable,
    scan_javascript_sources,
)


class TestImpactError(ValueError):
    """A test-impact report could not be built from the requested Git worktree."""

    __test__ = False


def _git(root: Path, *args: str) -> bytes:
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=root,
            check=False,
            capture_output=True,
            timeout=10,
            env={**os.environ, "GIT_OPTIONAL_LOCKS": "0", "GIT_TERMINAL_PROMPT": "0"},
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise TestImpactError(f"git command failed: {exc}") from exc
    if result.returncode:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise TestImpactError(
            f"git {' '.join(args)} failed: {detail or result.returncode}"
        )
    return result.stdout


def _repo_root(repo: Path) -> Path:
    raw = _git(repo, "rev-parse", "--show-toplevel")
    try:
        return Path(os.fsdecode(raw).strip()).resolve(strict=True)
    except (OSError, UnicodeError) as exc:
        raise TestImpactError(f"cannot resolve Git worktree root: {exc}") from exc


def _changed_paths(root: Path, base: str) -> list[dict[str, str]]:
    if not base or base.startswith("-") or "\0" in base:
        raise TestImpactError("base must be a Git commit or ref name")
    _git(root, "rev-parse", "--verify", "--end-of-options", f"{base}^{{commit}}")
    raw = _git(root, "diff", "--no-renames", "--name-status", "-z", base, "--")
    fields = raw.split(b"\0")
    changes: dict[str, str] = {}
    index = 0
    while index < len(fields) and fields[index]:
        if index + 1 >= len(fields):
            raise TestImpactError("Git returned an incomplete changed-path record")
        try:
            status = fields[index].decode("ascii", errors="strict")
            path = os.fsdecode(fields[index + 1])
        except (UnicodeDecodeError, ValueError) as exc:
            raise TestImpactError(
                "Git returned an invalid changed-path record"
            ) from exc
        if not path:
            raise TestImpactError("Git returned an empty changed path")
        changes[path] = status
        index += 2

    untracked = _git(root, "ls-files", "--others", "--exclude-standard", "-z", "--")
    for raw_path in untracked.split(b"\0"):
        if raw_path:
            changes[os.fsdecode(raw_path)] = "??"
    return [{"path": path, "status": changes[path]} for path in sorted(changes)]


def _is_test_path(path: str) -> bool:
    parts = PurePosixPath(path).parts
    name = parts[-1].lower() if parts else ""
    suffix = PurePosixPath(path).suffix.lower()
    if suffix not in {".py", *SOURCE_EXTENSIONS}:
        return False
    if any(part.lower() in {"test", "tests", "__tests__"} for part in parts[:-1]):
        return True
    stem = name[: -len(suffix)] if suffix else name
    if suffix != ".py" and stem.endswith((".test", ".spec")):
        return True
    if any(
        part.lower() in {"vendor", "site-packages"} for part in parts[:-1]
    ):
        return False
    if suffix == ".py" and any(part.lower() in {"src", "lib"} for part in parts[:-1]):
        return False
    return suffix == ".py" and (name.startswith("test_") or name.endswith("_test.py"))


def _test_name_matches(changed_path: str, candidate_path: str) -> bool:
    source_name = PurePosixPath(changed_path).stem.lower()
    test_name = PurePosixPath(candidate_path).stem.lower()
    if test_name.endswith((".test", ".spec")):
        test_name = test_name.rsplit(".", 1)[0]
    return test_name in {f"test_{source_name}", f"{source_name}_test", source_name}


def build_test_impact_report(repo: Path, *, base: str) -> dict[str, Any]:
    """List likely tests for changes from ``base`` to the current worktree.

    The report prioritizes tests. It never claims that a static graph proves a
    complete test set or that it is safe to skip the full suite.
    """
    root = _repo_root(repo)
    changes = _changed_paths(root, base)
    deleted_python = {
        change["path"]
        for change in changes
        if change["status"] == "D"
        and PurePosixPath(change["path"]).suffix.lower() == ".py"
    }
    rows, scan_summary = scan_python_sources(
        root, namespace="__test_impact__", skip_paths=deleted_python
    )
    changed_js_paths = {
        change["path"] for change in changes
        if PurePosixPath(change["path"]).suffix.lower() in SOURCE_EXTENSIONS
    }
    deleted_js = {
        change["path"] for change in changes
        if change["status"] == "D" and change["path"] in changed_js_paths
    }
    js_scan_summary: dict[str, Any] | None = None
    js_parser_missing = False
    if changed_js_paths:
        try:
            js_rows, js_scan_summary = scan_javascript_sources(
                root, namespace="__test_impact__", skip_paths=deleted_js
            )
            rows.extend(js_rows)
        except SourceParserUnavailable:
            js_parser_missing = True
    head = str(scan_summary["git_head"])

    nodes = {row["id"]: row for row in rows if row.get("record_type") == "node"}
    nodes_by_path: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for node in nodes.values():
        path = node.get("props", {}).get("path")
        if isinstance(path, str):
            nodes_by_path[path].append(node)

    incoming: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for edge in rows:
        if edge.get("record_type") == "edge" and edge.get("rel_type") in {
            "CALLS",
            "IMPORTS",
        }:
            incoming[str(edge["dst_id"])].append(edge)

    candidates: dict[str, set[str]] = defaultdict(set)
    changed_paths = {change["path"] for change in changes}
    for path in sorted(changed_paths):
        if _is_test_path(path):
            candidates[path].add("changed test file")

    changed_python_paths = {
        path for path in changed_paths if PurePosixPath(path).suffix.lower() == ".py"
    }
    changed_source_paths = changed_python_paths | changed_js_paths
    tracked_changed_sources = changed_source_paths & nodes_by_path.keys()

    # Walk callers and importers from changed symbols. Static graph links remain hints.
    queue: deque[tuple[str, str, str, tuple[str, ...], tuple[str, ...]]] = deque()
    visited: set[tuple[str, str]] = set()
    mapped_changed_sources: set[str] = set()
    evidence_paths: dict[str, dict[str, tuple[tuple[str, ...], tuple[str, ...]]]] = (
        defaultdict(dict)
    )
    for path in sorted(tracked_changed_sources):
        for node in nodes_by_path[path]:
            label = str(node.get("label", path))
            queue.append((str(node["id"]), label, path, (label,), ()))

    while queue:
        target_id, target_label, origin_path, symbol_path, relation_path = (
            queue.popleft()
        )
        visit_key = (target_id, origin_path)
        if visit_key in visited:
            continue
        visited.add(visit_key)
        for edge in incoming.get(target_id, []):
            source_id = str(edge["src_id"])
            source = nodes.get(source_id)
            if source is None:
                continue
            source_path = source.get("props", {}).get("path")
            if not isinstance(source_path, str):
                continue
            relation = str(edge["rel_type"])
            source_label = str(source.get("label", source_path))
            next_symbol_path = (source_label, *symbol_path)
            next_relation_path = (relation, *relation_path)
            if _is_test_path(source_path):
                candidates[source_path].add(f"{relation} graph reaches {target_label}")
                mapped_changed_sources.add(origin_path)
                evidence_paths[source_path].setdefault(
                    origin_path, (next_symbol_path, next_relation_path)
                )
            queue.append(
                (
                    source_id,
                    source_label,
                    origin_path,
                    next_symbol_path,
                    next_relation_path,
                )
            )

    tracked_test_paths = sorted(path for path in nodes_by_path if _is_test_path(path))
    for source_path in sorted(changed_source_paths):
        for test_path in tracked_test_paths:
            if _test_name_matches(source_path, test_path):
                candidates[test_path].add(f"test filename matches {source_path}")
                mapped_changed_sources.add(source_path)

    non_source_changes = sorted(
        path for path in changed_paths
        if PurePosixPath(path).suffix.lower() != ".py"
        and PurePosixPath(path).suffix.lower() not in SOURCE_EXTENSIONS
    )
    untracked_python = sorted(
        change["path"]
        for change in changes
        if change["status"] == "??"
        and PurePosixPath(change["path"]).suffix.lower() == ".py"
    )
    untracked_js = sorted(
        change["path"] for change in changes
        if change["status"] == "??"
        and PurePosixPath(change["path"]).suffix.lower() in SOURCE_EXTENSIONS
    )
    deleted_or_unscanned_sources = sorted(
        deleted_python | deleted_js | (changed_source_paths - nodes_by_path.keys())
    )
    unmapped_sources = sorted(tracked_changed_sources - mapped_changed_sources)
    full_suite_reasons: list[str] = []
    if non_source_changes:
        full_suite_reasons.append(
            "non-Python/JavaScript/TypeScript files changed; their runtime dependencies are not modeled"
        )
    if untracked_python:
        full_suite_reasons.append(
            "untracked Python files are not included in the source graph"
        )
    if untracked_js:
        full_suite_reasons.append(
            "untracked JavaScript/TypeScript files are not included in the source graph"
        )
    if deleted_or_unscanned_sources:
        full_suite_reasons.append(
            "deleted or unscanned source files cannot be traced from the current graph"
        )
    if unmapped_sources:
        full_suite_reasons.append(
            "some changed source files have no linked or convention-matched test"
        )
    if changed_js_paths and js_parser_missing:
        full_suite_reasons.append(
            'JavaScript/TypeScript links were not scanned; install the optional "source-js" extra'
        )
    if js_scan_summary and js_scan_summary["analysis_status"] == "incomplete":
        incomplete_details = [
            *js_scan_summary.get("parse_error_paths", []),
            *js_scan_summary.get("tsconfig_errors", []),
        ]
        full_suite_reasons.append(
            "JavaScript/TypeScript analysis is incomplete"
            + (": " + "; ".join(incomplete_details) if incomplete_details else "")
        )
    if changes and not candidates:
        full_suite_reasons.append("the graph found no test candidate")

    try:
        base_commit = _git(
            root, "rev-parse", "--verify", "--end-of-options", f"{base}^{{commit}}"
        )
        base_sha = base_commit.decode("ascii", errors="strict").strip()
    except UnicodeDecodeError as exc:
        raise TestImpactError("Git returned an invalid base commit id") from exc

    return {
        "schema_version": "acg-test-impact-v1",
        "base": {"ref": base, "commit": base_sha},
        "head": head,
        "changed_files": changes,
        "test_candidates": [
            {
                "path": path,
                "reasons": sorted(reasons),
                "dependency_paths": [
                    {
                        "changed_source": source_path,
                        "symbols": list(symbols),
                        "relationships": list(relationships),
                    }
                    for source_path, (symbols, relationships) in sorted(
                        evidence_paths.get(path, {}).items()
                    )
                ],
            }
            for path, reasons in sorted(candidates.items())
        ],
        "full_suite_recommended": bool(changes),
        "full_suite_reasons": sorted(set(full_suite_reasons)),
        "analysis_limits": [
            "Python candidates use static calls and imports; JavaScript/TypeScript candidates use literal ES imports, re-exports, and supported local tsconfig paths.",
            "Dynamic imports, CommonJS require calls, generated code, non-source runtime links, and test discovery rules can be missed.",
            "A changed file seeds every symbol in that file; a dependency path does not identify the changed line.",
            "Use this report to prioritize tests. It does not prove that omitted tests are safe to skip.",
        ],
        "scan": {
            "python_files": scan_summary["files"],
            "graph_nodes": scan_summary["nodes"],
            "graph_edges": scan_summary["edges"],
            "unresolved_calls": scan_summary["unresolved_calls"],
            "unresolved_imports": scan_summary["unresolved_imports"],
            "scan_state": scan_summary["scan_state"],
            "javascript_typescript": js_scan_summary or {
                "files": 0,
                "nodes": 0,
                "edges": 0,
                "parser_available": False if js_parser_missing else None,
                "scan_state": "not_requested" if not changed_js_paths else "unavailable",
            },
        },
    }


__all__ = ["TestImpactError", "build_test_impact_report"]
