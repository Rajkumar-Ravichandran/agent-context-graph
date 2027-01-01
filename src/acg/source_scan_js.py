"""Deterministic, read-only extraction of local JavaScript and TypeScript imports."""

from __future__ import annotations

import hashlib
import os
import subprocess
from pathlib import Path, PurePosixPath
from typing import Any

from .source_scan import (
    MAX_SOURCE_FILE_BYTES,
    MAX_SOURCE_FILES,
    MAX_TOTAL_SOURCE_BYTES,
    SOURCE_FILE_EXTENSIONS,
    SourceScanError,
    _edge_id,
    _read_tracked_file,
)

SOURCE_EXTENSIONS = SOURCE_FILE_EXTENSIONS - {".py"}
RESOLUTION_EXTENSIONS = (".ts", ".tsx", ".js", ".jsx", ".mts", ".cts", ".mjs", ".cjs")


class SourceParserUnavailable(SourceScanError):
    """The optional tree-sitter packages are not installed."""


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
        raise SourceScanError(f"git command failed: {exc}") from exc
    if result.returncode:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise SourceScanError(
            f"git {' '.join(args)} failed: {detail or result.returncode}"
        )
    return result.stdout


def _parser_for(path: str) -> tuple[Any, str]:
    try:
        import tree_sitter_javascript
        import tree_sitter_typescript
        from tree_sitter import Language, Parser
    except ImportError as exc:
        raise SourceParserUnavailable(
            "JavaScript and TypeScript scanning needs the optional dependencies; "
            'install them with `pip install -e ".[source-js]"'
        ) from exc

    suffix = PurePosixPath(path).suffix.lower()
    if suffix in {".tsx", ".jsx"}:
        language = Language(
            tree_sitter_typescript.language_tsx()
            if suffix == ".tsx"
            else tree_sitter_javascript.language()
        )
        return Parser(language), "tsx" if suffix == ".tsx" else "jsx"
    if suffix in {".ts", ".mts", ".cts"}:
        return Parser(
            Language(tree_sitter_typescript.language_typescript())
        ), "typescript"
    return Parser(Language(tree_sitter_javascript.language())), "javascript"


def _source_specifier(node: Any, content: bytes) -> str | None:
    source = node.child_by_field_name("source")
    if source is None or source.type != "string":
        return None
    raw = content[source.start_byte : source.end_byte]
    if len(raw) < 2 or raw[:1] not in {b"'", b'"'} or raw[-1:] != raw[:1]:
        return None
    try:
        value = raw[1:-1].decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        return None
    return value if value.startswith(".") else None


def _resolve_local_import(
    path: str, specifier: str, modules: dict[str, str]
) -> tuple[str | None, bool]:
    parent = PurePosixPath(path).parent
    candidate = (parent / specifier).as_posix()
    parts: list[str] = []
    for part in PurePosixPath(candidate).parts:
        if part in {"", "."}:
            continue
        if part == "..":
            if not parts:
                return None, False
            parts.pop()
        else:
            parts.append(part)
    normalized = PurePosixPath(*parts).as_posix()
    exact = modules.get(normalized)
    if exact:
        return exact, False

    suffix = PurePosixPath(normalized).suffix.lower()
    if suffix:
        replacements: tuple[str, ...] = ()
        if suffix == ".js":
            replacements = (".ts", ".tsx", ".jsx")
        elif suffix == ".mjs":
            replacements = (".mts",)
        elif suffix == ".cjs":
            replacements = (".cts",)
        targets = sorted(
            {
                modules[normalized[: -len(suffix)] + replacement]
                for replacement in replacements
                if normalized[: -len(suffix)] + replacement in modules
            }
        )
        return (targets[0], False) if len(targets) == 1 else (None, len(targets) > 1)

    matches = [
        modules[f"{normalized}{extension}"]
        for extension in RESOLUTION_EXTENSIONS
        if f"{normalized}{extension}" in modules
    ]
    matches.extend(
        modules[f"{normalized}/index{extension}"]
        for extension in RESOLUTION_EXTENSIONS
        if f"{normalized}/index{extension}" in modules
    )
    unique = sorted(set(matches))
    return (unique[0], False) if len(unique) == 1 else (None, len(unique) > 1)


def scan_javascript_sources(
    repo: Path,
    *,
    namespace: str,
    skip_paths: set[str] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Build deterministic module and local-import records for tracked JS/TS files.

    The scanner reads source files but does not import or execute them. It follows only
    literal, relative ES imports and re-exports. Runtime resolution remains out of scope.
    """
    if not isinstance(namespace, str) or not namespace.strip():
        raise SourceScanError("namespace must be a non-empty string")
    if not repo.is_dir():
        raise SourceScanError(f"repository path is not a directory: {repo}")
    try:
        root = Path(
            os.fsdecode(_git(repo, "rev-parse", "--show-toplevel")).strip()
        ).resolve(strict=True)
        head = (
            _git(root, "rev-parse", "--verify", "HEAD")
            .decode("ascii", errors="strict")
            .strip()
        )
        raw_paths = _git(root, "ls-files", "-z", "--cached")
        paths = sorted(
            {
                item.decode("utf-8", errors="strict")
                for item in raw_paths.split(b"\0")
                if item
                and PurePosixPath(os.fsdecode(item)).suffix.lower() in SOURCE_EXTENSIONS
            }
        )
    except (OSError, UnicodeError) as exc:
        raise SourceScanError(f"cannot read tracked source metadata: {exc}") from exc
    excluded = skip_paths or set()
    if any(not isinstance(path, str) or not path for path in excluded):
        raise SourceScanError(
            "skip_paths must contain non-empty repository-relative paths"
        )
    paths = [path for path in paths if path not in excluded]
    if len(paths) > MAX_SOURCE_FILES:
        raise SourceScanError(
            f"tracked JavaScript/TypeScript file count exceeds {MAX_SOURCE_FILES}"
        )

    status = _git(
        root,
        "status",
        "--porcelain=v1",
        "--untracked-files=no",
        "--",
        "*.js",
        "*.jsx",
        "*.ts",
        "*.tsx",
        "*.mjs",
        "*.cjs",
        "*.mts",
        "*.cts",
    )
    scan_state = "dirty_worktree" if status.strip() else "clean_worktree"
    total_bytes = 0
    records: list[tuple[str, bytes, Any | None, str]] = []
    parse_error_paths: list[str] = []
    for path in paths:
        content = _read_tracked_file(root, path)
        total_bytes += len(content)
        if total_bytes > MAX_TOTAL_SOURCE_BYTES:
            raise SourceScanError(
                f"tracked JavaScript/TypeScript source exceeds {MAX_TOTAL_SOURCE_BYTES} total bytes"
            )
        if len(content) > MAX_SOURCE_FILE_BYTES:
            raise SourceScanError(
                f"tracked source file exceeds {MAX_SOURCE_FILE_BYTES} bytes: {path}"
            )
        try:
            content.decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise SourceScanError(
                f"invalid UTF-8 in {path} at byte {exc.start}"
            ) from exc
        parser, language = _parser_for(path)
        tree = parser.parse(content)
        if tree.root_node.has_error:
            parse_error_paths.append(path)
            tree = None
        records.append((path, content, tree, language))

    modules = {path: f"code:module:{path}" for path, _, _, _ in records}
    rows: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    unresolved_imports = 0
    ambiguous_imports = 0
    for path, content, tree, language in records:
        module_id = modules[path]
        rows.append(
            {
                "record_type": "node",
                "id": module_id,
                "namespace": namespace,
                "kind": "entity",
                "label": f"module {path}",
                "props": {
                    "symbol_kind": "module",
                    "language": language,
                    "path": path,
                    "line_start": 1,
                    "line_end": max(
                        1, content.count(b"\n") + (not content.endswith(b"\n"))
                    ),
                    "content_sha256": hashlib.sha256(content).hexdigest(),
                    "git_head": head,
                    "scan_state": scan_state,
                    "parse_status": "incomplete" if tree is None else "complete",
                },
            }
        )
        if tree is None:
            continue
        stack = [tree.root_node]
        while stack:
            node = stack.pop()
            if node.type in {"import_statement", "export_statement"}:
                specifier = _source_specifier(node, content)
                if specifier is not None:
                    target_path, ambiguous = _resolve_local_import(
                        path, specifier, modules
                    )
                    if target_path is None:
                        unresolved_imports += 1
                        ambiguous_imports += int(ambiguous)
                    else:
                        target_id = target_path
                        line, column = node.start_point.row + 1, node.start_point.column
                        detail = f"{node.type}:{specifier}"
                        edges.append(
                            {
                                "record_type": "edge",
                                "id": _edge_id(
                                    "IMPORTS",
                                    module_id,
                                    target_id,
                                    path,
                                    line,
                                    column,
                                    detail,
                                ),
                                "namespace": namespace,
                                "src_id": module_id,
                                "dst_id": target_id,
                                "rel_type": "IMPORTS",
                                "props": {
                                    "path": path,
                                    "line": line,
                                    "column": column,
                                    "import_name": specifier,
                                    "resolution": "relative_local_static",
                                    "evidence_class": "EXTRACTED",
                                },
                            }
                        )
            stack.extend(reversed(node.children))

    rows.sort(key=lambda row: row["id"])
    edges.sort(key=lambda row: row["id"])
    output = [*rows, *edges]
    return output, {
        "git_head": head,
        "repo_root": str(root),
        "files": len(records),
        "nodes": len(rows),
        "edges": len(edges),
        "unresolved_imports": unresolved_imports,
        "ambiguous_imports": ambiguous_imports,
        "analysis_status": "incomplete" if parse_error_paths else "complete",
        "parse_errors": len(parse_error_paths),
        "parse_error_paths": parse_error_paths,
        "scan_state": scan_state,
        "languages": sorted({language for _, _, _, language in records}),
    }


__all__ = ["SourceParserUnavailable", "scan_javascript_sources"]
