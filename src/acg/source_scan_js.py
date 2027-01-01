"""Deterministic, read-only extraction of local JavaScript and TypeScript imports."""

from __future__ import annotations

import hashlib
import json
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
    return value


def _jsonc_loads(content: bytes) -> Any:
    """Load the JSON-with-comments form commonly used by tsconfig files."""
    text = content.decode("utf-8", errors="strict")
    text = text.removeprefix("\ufeff")
    output: list[str] = []
    index = 0
    in_string = False
    escaped = False
    while index < len(text):
        char = text[index]
        following = text[index + 1] if index + 1 < len(text) else ""
        if in_string:
            output.append(char)
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            index += 1
            continue
        if char == '"':
            in_string = True
            output.append(char)
            index += 1
            continue
        if char == "/" and following == "/":
            output.extend("  ")
            index += 2
            while index < len(text) and text[index] not in "\r\n":
                output.append(" ")
                index += 1
            continue
        if char == "/" and following == "*":
            output.extend("  ")
            index += 2
            while index < len(text):
                if text[index : index + 2] == "*/":
                    output.extend("  ")
                    index += 2
                    break
                output.append(text[index] if text[index] in "\r\n" else " ")
                index += 1
            else:
                raise ValueError("unterminated block comment")
            continue
        output.append(char)
        index += 1

    text = "".join(output)
    output = []
    index = 0
    in_string = False
    escaped = False
    while index < len(text):
        char = text[index]
        if in_string:
            output.append(char)
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            index += 1
            continue
        if char == '"':
            in_string = True
            output.append(char)
            index += 1
            continue
        if char == ",":
            lookahead = index + 1
            while lookahead < len(text) and text[lookahead].isspace():
                lookahead += 1
            if lookahead < len(text) and text[lookahead] in "]}":
                index += 1
                continue
        output.append(char)
        index += 1
    return json.loads("".join(output))


def _normal_repo_path(path: str) -> str | None:
    if PurePosixPath(path).is_absolute():
        return None
    parts: list[str] = []
    for part in PurePosixPath(path).parts:
        if part in {"", "."}:
            continue
        if part == "..":
            if not parts:
                return None
            parts.pop()
        else:
            parts.append(part)
    return PurePosixPath(*parts).as_posix() if parts else "."


def _load_tsconfig_rules(
    root: Path, config_paths: list[str], tracked_paths: set[str]
) -> tuple[dict[str, list[tuple[str, list[tuple[str, str]]]]], list[str]]:
    """Return path rules by config directory and safe configuration diagnostics."""
    rules: dict[str, list[tuple[str, list[tuple[str, str]]]]] = {}
    errors: list[str] = []

    def load_config(
        config_path: str, ancestors: frozenset[str]
    ) -> tuple[
        tuple[tuple[str, str] | None, tuple[str, dict[str, Any]] | None] | None,
        list[str],
    ]:
        if config_path in ancestors:
            return None, [f"{config_path}: tsconfig extends cycle detected"]
        try:
            config = _jsonc_loads(_read_tracked_file(root, config_path))
        except (UnicodeError, ValueError, OSError, SourceScanError) as exc:
            return None, [f"{config_path}: {exc}"]
        if not isinstance(config, dict):
            return None, [f"{config_path}: expected a JSON object"]
        compiler = config.get("compilerOptions", {})
        if not isinstance(compiler, dict):
            return None, [f"{config_path}: compilerOptions must be an object"]

        config_dir = PurePosixPath(config_path).parent
        base_setting: tuple[str, str] | None = None
        paths_setting: tuple[str, dict[str, Any]] | None = None
        extends = config.get("extends")
        if extends is not None:
            if isinstance(extends, str):
                extended_configs = [extends]
            elif (
                isinstance(extends, list)
                and extends
                and all(isinstance(item, str) for item in extends)
            ):
                extended_configs = extends
            else:
                return None, [
                    f"{config_path}: inherited tsconfig options are not followed"
                ]
            for extend in extended_configs:
                if not extend.startswith(("./", "../")):
                    return None, [
                        f"{config_path}: inherited tsconfig options are not followed"
                    ]
                extended_path = _normal_repo_path((config_dir / extend).as_posix())
                if extended_path is None:
                    return None, [
                        f"{config_path}: extended config resolves outside the repository"
                    ]
                if not PurePosixPath(extended_path).suffix:
                    extended_path += ".json"
                if extended_path not in tracked_paths:
                    return None, [
                        f"{config_path}: extended config {extended_path!r} is not tracked"
                    ]
                inherited, inherited_errors = load_config(
                    extended_path, ancestors | {config_path}
                )
                if inherited_errors:
                    return None, inherited_errors
                assert inherited is not None
                inherited_base, inherited_paths = inherited
                if inherited_base is not None:
                    base_setting = inherited_base
                if inherited_paths is not None:
                    paths_setting = inherited_paths

        if "baseUrl" in compiler:
            raw_base = compiler["baseUrl"]
            if not isinstance(raw_base, str):
                return None, [
                    f"{config_path}: compilerOptions.baseUrl must be a string"
                ]
            base_setting = (config_path, raw_base)
        if "paths" in compiler:
            paths = compiler["paths"]
            if paths is None:
                paths = {}
            if not isinstance(paths, dict):
                return None, [f"{config_path}: compilerOptions.paths must be an object"]
            paths_setting = (config_path, paths)
        return (base_setting, paths_setting), []

    for config_path in config_paths:
        config_dir = PurePosixPath(config_path).parent
        rules[config_dir.as_posix()] = []
        effective, config_errors = load_config(config_path, frozenset())
        if config_errors:
            errors.extend(config_errors)
            continue
        assert effective is not None
        base_setting, paths_setting = effective
        if paths_setting is None:
            continue
        paths_config, paths = paths_setting
        base_config, raw_base = base_setting or (paths_config, ".")
        base_config_dir = PurePosixPath(base_config).parent
        base_dir = _normal_repo_path((base_config_dir / raw_base).as_posix())
        if base_dir is None:
            errors.append(f"{base_config}: baseUrl resolves outside the repository")
            continue
        config_rules: list[tuple[str, list[tuple[str, str]]]] = []
        for pattern, targets in paths.items():
            if not isinstance(pattern, str) or not isinstance(targets, list):
                errors.append(f"{paths_config}: invalid path mapping")
                continue
            if pattern.count("*") > 1:
                errors.append(f"{paths_config}: unsupported path pattern {pattern!r}")
                continue
            if not all(isinstance(target, str) for target in targets):
                errors.append(
                    f"{paths_config}: targets for {pattern!r} must be strings"
                )
                continue
            if not targets:
                errors.append(f"{paths_config}: targets for {pattern!r} are empty")
                continue
            resolved_targets: list[tuple[str, str]] = []
            for target in targets:
                if target.count("*") > 1 or ("*" in target) != ("*" in pattern):
                    errors.append(f"{paths_config}: unsupported target {target!r}")
                    continue
                marker = "__ACG_ALIAS_WILDCARD__"
                template = target.replace("*", marker)
                resolved_template = _normal_repo_path(
                    (PurePosixPath(base_dir) / template).as_posix()
                )
                if resolved_template is None:
                    errors.append(
                        f"{paths_config}: target {target!r} leaves repository"
                    )
                    continue
                if marker in resolved_template:
                    target_prefix, target_suffix = resolved_template.split(marker, 1)
                else:
                    target_prefix, target_suffix = resolved_template, ""
                resolved_targets.append((target_prefix, target_suffix))
            if resolved_targets:
                config_rules.append((pattern, resolved_targets))
        rules[config_dir.as_posix()] = config_rules
    return rules, sorted(set(errors))


def _rules_for_path(
    path: str, config_rules: dict[str, list[tuple[str, list[tuple[str, str]]]]]
) -> list[tuple[str, list[tuple[str, str]]]]:
    parent = PurePosixPath(path).parent
    for directory in (parent, *parent.parents):
        found = config_rules.get(directory.as_posix())
        if found is not None:
            return found
    return []


def _resolve_candidate(
    normalized: str, modules: dict[str, str]
) -> tuple[str | None, bool]:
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


def _resolve_local_import(
    path: str,
    specifier: str,
    modules: dict[str, str],
    tracked_paths: set[str],
    rules: list[tuple[str, list[tuple[str, str]]]],
) -> tuple[str | None, bool, str | None]:
    """Resolve relative imports and local tsconfig paths; ignore package imports."""
    if specifier.startswith("."):
        candidate = _normal_repo_path(
            (PurePosixPath(path).parent / specifier).as_posix()
        )
        if candidate is None:
            return None, False, "relative_local_static"
        target, ambiguous = _resolve_candidate(candidate, modules)
        if (
            target is None
            and not ambiguous
            and _is_ignored_non_source(candidate, tracked_paths)
        ):
            return None, False, "ignored_non_source"
        return target, ambiguous, "relative_local_static"

    matches: list[tuple[int, int, str, list[tuple[str, str]]]] = []
    for pattern, targets in rules:
        if "*" not in pattern:
            if specifier == pattern:
                matches.append((1, len(pattern), "", targets))
        else:
            prefix, suffix = pattern.split("*", 1)
            if not (specifier.startswith(prefix) and specifier.endswith(suffix)):
                continue
            middle = specifier[
                len(prefix) : len(specifier) - len(suffix) if suffix else None
            ]
            matches.append((0, len(prefix), middle, targets))
    if not matches:
        return None, False, None
    _, _, middle, targets = max(matches, key=lambda item: (item[0], item[1]))
    for target_prefix, target_suffix in targets:
        candidate = _normal_repo_path(f"{target_prefix}{middle}{target_suffix}")
        if candidate is None:
            continue
        target, ambiguous = _resolve_candidate(candidate, modules)
        if target is not None or ambiguous:
            return target, ambiguous, "tsconfig_paths"
        if _is_ignored_non_source(candidate, tracked_paths):
            return None, False, "ignored_non_source"
    return None, False, "tsconfig_paths"


def _is_ignored_non_source(candidate: str, tracked_paths: set[str]) -> bool:
    if (
        PurePosixPath(candidate).suffix.lower() not in SOURCE_EXTENSIONS
        and candidate in tracked_paths
    ):
        return True
    return any(
        part in {".next", "node_modules", "dist", "build", ".turbo"}
        for part in PurePosixPath(candidate).parts
    )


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
        tracked_paths = sorted(
            {
                item.decode("utf-8", errors="strict")
                for item in raw_paths.split(b"\0")
                if item
            }
        )
        paths = [
            path
            for path in tracked_paths
            if PurePosixPath(path).suffix.lower() in SOURCE_EXTENSIONS
        ]
    except (OSError, UnicodeError) as exc:
        raise SourceScanError(f"cannot read tracked source metadata: {exc}") from exc
    excluded = skip_paths or set()
    if any(not isinstance(path, str) or not path for path in excluded):
        raise SourceScanError(
            "skip_paths must contain non-empty repository-relative paths"
        )
    paths = [path for path in paths if path not in excluded]
    config_paths = [
        path for path in tracked_paths if PurePosixPath(path).name == "tsconfig.json"
    ]
    config_rules, config_errors = _load_tsconfig_rules(
        root, config_paths, set(tracked_paths)
    )
    tracked_path_set = set(tracked_paths)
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
        records.append((path, content, tree, language))

    modules = {path: f"code:module:{path}" for path, _, _, _ in records}
    rows: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    parse_error_path_set = set(parse_error_paths)
    unresolved_imports = 0
    ambiguous_imports = 0
    alias_imports = 0
    unresolved_aliases = 0
    unresolved_import_details: list[dict[str, Any]] = []
    ignored_non_source_imports = 0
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
                    "parse_status": "incomplete"
                    if path in parse_error_path_set
                    else "complete",
                },
            }
        )
        if tree is None:
            continue
        stack = [tree.root_node]
        while stack:
            node = stack.pop()
            if node.is_error or node.is_missing:
                continue
            if (
                node.type in {"import_statement", "export_statement"}
                and not node.has_error
            ):
                specifier = _source_specifier(node, content)
                if specifier is not None:
                    target_path, ambiguous, resolution = _resolve_local_import(
                        path,
                        specifier,
                        modules,
                        tracked_path_set,
                        _rules_for_path(path, config_rules),
                    )
                    if resolution == "tsconfig_paths":
                        alias_imports += 1
                    if resolution is None:
                        pass
                    elif resolution == "ignored_non_source":
                        ignored_non_source_imports += 1
                    elif target_path is None:
                        unresolved_imports += 1
                        ambiguous_imports += int(ambiguous)
                        unresolved_aliases += int(resolution == "tsconfig_paths")
                        unresolved_import_details.append(
                            {
                                "path": path,
                                "line": node.start_point.row + 1,
                                "column": node.start_point.column,
                                "specifier": specifier,
                                "resolution": resolution,
                                "ambiguous": ambiguous,
                            }
                        )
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
                                    "resolution": resolution,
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
        "analysis_status": "incomplete"
        if parse_error_paths or config_errors
        else "complete",
        "parse_errors": len(parse_error_paths),
        "parse_error_paths": parse_error_paths,
        "tsconfig_paths": len(config_paths),
        "tsconfig_errors": config_errors,
        "alias_imports": alias_imports,
        "unresolved_aliases": unresolved_aliases,
        "unresolved_import_details": sorted(
            unresolved_import_details,
            key=lambda item: (
                item["path"],
                item["line"],
                item["column"],
                item["specifier"],
            ),
        ),
        "ignored_non_source_imports": ignored_non_source_imports,
        "scan_state": scan_state,
        "languages": sorted({language for _, _, _, language in records}),
    }


__all__ = ["SourceParserUnavailable", "scan_javascript_sources"]
