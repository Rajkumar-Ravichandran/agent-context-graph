"""Deterministic, read-only extraction of Python source relationships."""

from __future__ import annotations

import ast
import hashlib
import json
import os
import stat
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any

MAX_SOURCE_FILES = 10_000
MAX_SOURCE_FILE_BYTES = 1_000_000
MAX_TOTAL_SOURCE_BYTES = 64_000_000
MAX_GRAPH_PROPS_BYTES = 64_000
MAX_JSONL_LINE_BYTES = 256_000
SOURCE_FILE_EXTENSIONS = {".cjs", ".cts", ".js", ".jsx", ".mjs", ".mts", ".py", ".ts", ".tsx"}


class SourceScanError(ValueError):
    """A source tree could not be scanned without ambiguity or data loss."""


@dataclass
class _FileRecord:
    path: str
    module_name: str
    package_name: str
    content: bytes
    tree: ast.Module
    content_hash: str
    module_id: str
    nodes: list[dict[str, Any]] = field(default_factory=list)
    definitions: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    class_names: set[str] = field(default_factory=set)


def _git(repo: Path, *args: str) -> bytes:
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=repo,
            check=False,
            capture_output=True,
            timeout=10,
            env={**os.environ, "GIT_OPTIONAL_LOCKS": "0", "GIT_TERMINAL_PROMPT": "0"},
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise SourceScanError(f"git command failed: {exc}") from exc
    if result.returncode:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise SourceScanError(f"git {' '.join(args)} failed: {detail or result.returncode}")
    return result.stdout


def _repo_metadata(repo: Path) -> tuple[Path, str, bool, list[str]]:
    if not repo.is_dir():
        raise SourceScanError(f"repository path is not a directory: {repo}")
    root_raw = _git(repo, "rev-parse", "--show-toplevel")
    try:
        root = Path(os.fsdecode(root_raw).strip()).resolve(strict=True)
    except (OSError, UnicodeError) as exc:
        raise SourceScanError(f"cannot resolve Git worktree root: {exc}") from exc
    head = _git(root, "rev-parse", "--verify", "HEAD").decode("ascii", errors="strict").strip()
    listed = _git(root, "ls-files", "-z", "--cached", "--", "*.py")
    try:
        paths = [item.decode("utf-8", errors="strict") for item in listed.split(b"\0") if item]
    except UnicodeDecodeError as exc:
        raise SourceScanError("tracked Python path is not valid UTF-8") from exc
    paths = sorted(set(paths))
    if len(paths) > MAX_SOURCE_FILES:
        raise SourceScanError(f"tracked Python file count exceeds {MAX_SOURCE_FILES}")
    dirty = bool(_git(root, "status", "--porcelain=v1", "--untracked-files=no", "--", "*.py").strip())
    return root, head, dirty, paths


def _read_tracked_file(root: Path, relative_path: str) -> bytes:
    relative = PurePosixPath(relative_path)
    if relative.is_absolute() or not relative.parts or any(part in {"", ".", ".."} for part in relative.parts):
        raise SourceScanError(f"unsafe tracked path: {relative_path!r}")

    directory_flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    file_flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    directory_fd: int | None = None
    file_fd: int | None = None
    try:
        directory_fd = os.open(root, directory_flags)
        for part in relative.parts[:-1]:
            next_fd = os.open(part, directory_flags, dir_fd=directory_fd)
            os.close(directory_fd)
            directory_fd = next_fd
        file_fd = os.open(relative.parts[-1], file_flags, dir_fd=directory_fd)
        metadata = os.fstat(file_fd)
        if not stat.S_ISREG(metadata.st_mode):
            raise SourceScanError(f"unsafe tracked path is not a regular file: {relative_path}")
        if metadata.st_size > MAX_SOURCE_FILE_BYTES:
            raise SourceScanError(
                f"tracked Python file exceeds {MAX_SOURCE_FILE_BYTES} bytes: {relative_path}"
            )
        chunks: list[bytes] = []
        remaining = MAX_SOURCE_FILE_BYTES + 1
        while remaining:
            chunk = os.read(file_fd, min(65_536, remaining))
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        content = b"".join(chunks)
        if len(content) > MAX_SOURCE_FILE_BYTES:
            raise SourceScanError(
                f"tracked Python file grew beyond {MAX_SOURCE_FILE_BYTES} bytes: {relative_path}"
            )
        return content
    except SourceScanError:
        raise
    except OSError as exc:
        raise SourceScanError(f"cannot safely read {relative_path}: {exc.strerror or exc}") from exc
    finally:
        if file_fd is not None:
            os.close(file_fd)
        if directory_fd is not None:
            os.close(directory_fd)


def tracked_source_paths(root: Path) -> set[str]:
    """Return tracked Python and JavaScript-family source paths in a worktree."""
    listed = _git(root, "ls-files", "-z", "--cached")
    try:
        return {
            item.decode("utf-8", errors="strict")
            for item in listed.split(b"\0")
            if item
            and PurePosixPath(os.fsdecode(item)).suffix.lower() in SOURCE_FILE_EXTENSIONS
        }
    except UnicodeDecodeError as exc:
        raise SourceScanError("tracked source path is not valid UTF-8") from exc


def _module_name(path: str) -> str:
    parts = list(PurePosixPath(path).with_suffix("").parts)
    if parts and parts[-1] == "__init__":
        parts.pop()
    if len(parts) > 1 and parts[0] == "src":
        parts.pop(0)
    return ".".join(parts) or "__root__"


def _symbol_id(path: str, qualified_name: str, line: int, column: int) -> str:
    return f"code:symbol:{path}:{qualified_name}:{line}:{column}"


def _edge_id(rel_type: str, src_id: str, dst_id: str, path: str, line: int, column: int, detail: str) -> str:
    identity = json.dumps(
        [rel_type, src_id, dst_id, path, line, column, detail],
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")
    return f"code:edge:{hashlib.sha256(identity).hexdigest()}"


def _dotted_name(node: ast.expr) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        parent = _dotted_name(node.value)
        return f"{parent}.{node.attr}" if parent else None
    return None


class _Definitions(ast.NodeVisitor):
    def __init__(self, record: _FileRecord, head: str, scan_state: str) -> None:
        self.record = record
        self.head = head
        self.scan_state = scan_state
        self.scope: list[str] = []
        self.owner_ids = [record.module_id]
        self.edges: list[tuple[str, str, str, ast.AST, str]] = []

    def _add_definition(self, node: ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef, kind: str) -> None:
        qualified_name = ".".join([*self.scope, node.name])
        node_id = _symbol_id(self.record.path, qualified_name, node.lineno, node.col_offset)
        row = {
            "record_type": "node",
            "id": node_id,
            "namespace": "__namespace__",
            "kind": "entity",
            "label": f"{kind} {self.record.module_name}.{qualified_name}",
            "props": {
                "symbol_kind": kind,
                "module": self.record.module_name,
                "qualified_name": qualified_name,
                "path": self.record.path,
                "line_start": node.lineno,
                "column_start": node.col_offset,
                "line_end": getattr(node, "end_lineno", node.lineno),
                "content_sha256": self.record.content_hash,
                "git_head": self.head,
                "scan_state": self.scan_state,
            },
        }
        self.record.nodes.append(row)
        self.record.definitions.setdefault(qualified_name, []).append(row)
        if kind == "class":
            self.record.class_names.add(qualified_name)
        self._edge(self.owner_ids[-1], node_id, "DEFINES", node, qualified_name)
        self.scope.append(node.name)
        self.owner_ids.append(node_id)
        for child in node.body:
            self.visit(child)
        self.owner_ids.pop()
        self.scope.pop()

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self._add_definition(node, "class")

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._add_definition(node, "function")

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._add_definition(node, "function")

    def _edge(self, src_id: str, dst_id: str, rel_type: str, node: ast.AST, detail: str) -> None:
        self.edges.append((src_id, dst_id, rel_type, node, detail))

class _Relationships(ast.NodeVisitor):
    def __init__(
        self,
        record: _FileRecord,
        modules: dict[str, _FileRecord],
        definitions_by_id: dict[str, tuple[_FileRecord, str, dict[str, Any]]],
    ) -> None:
        self.record = record
        self.modules = modules
        self.definitions_by_id = definitions_by_id
        self.owner_ids = [record.module_id]
        self.scope: list[str] = []
        self.current_class: str | None = None
        self.function_scopes: list[
            tuple[str, set[str], set[str], str | None, set[str], set[str]]
        ] = []
        self.edges: list[dict[str, Any]] = []
        self.imported_symbols: dict[str, str] = {}
        self.imported_modules: dict[str, set[str]] = {}
        self.ambiguous_imports: set[str] = set()
        module_bindings = _LocalBindings()
        for statement in record.tree.body:
            module_bindings.visit(statement)
        self.module_imports = module_bindings.imported_names
        self.module_assignments = module_bindings.other_bindings
        self.module_attribute_assignments = module_bindings.attribute_bindings
        self.unresolved_calls = 0
        self.unresolved_imports = 0

    def _add_edge(self, rel_type: str, src_id: str, dst_id: str, node: ast.AST, detail: str, props: dict[str, Any]) -> None:
        line = getattr(node, "lineno", 1)
        column = getattr(node, "col_offset", 0)
        self.edges.append({
            "record_type": "edge",
            "id": _edge_id(rel_type, src_id, dst_id, self.record.path, line, column, detail),
            "namespace": "__namespace__",
            "src_id": src_id,
            "dst_id": dst_id,
            "rel_type": rel_type,
            "props": {
                "path": self.record.path,
                "line": line,
                "column": column,
                "evidence_class": "INFERRED" if rel_type == "CALLS" else "EXTRACTED",
                **props,
            },
        })

    def _module_for_name(self, name: str) -> _FileRecord | None:
        return self.modules.get(name)

    def _target_definition(self, module_name: str, qualified_name: str) -> str | None:
        module = self._module_for_name(module_name)
        if module is None:
            return None
        definitions = module.definitions.get(qualified_name, [])
        return definitions[0]["id"] if len(definitions) == 1 else None

    def _resolve_module_member(self, module_name: str, member_path: str) -> str | None:
        parts = member_path.split(".") if member_path else []
        for prefix_length in range(len(parts), -1, -1):
            candidate_module = ".".join([module_name, *parts[:prefix_length]])
            if candidate_module not in self.modules:
                continue
            remaining = ".".join(parts[prefix_length:])
            if not remaining:
                return None
            return self._target_definition(candidate_module, remaining)
        return None

    def _local_binding_names(
        self, node: ast.FunctionDef | ast.AsyncFunctionDef
    ) -> tuple[set[str], set[str], set[str], set[str]]:
        names = {
            argument.arg
            for argument in [
                *node.args.posonlyargs,
                *node.args.args,
                *node.args.kwonlyargs,
                *([node.args.vararg] if node.args.vararg else []),
                *([node.args.kwarg] if node.args.kwarg else []),
            ]
        }
        collector = _LocalBindings()
        for child in node.body:
            collector.visit(child)
        collector.other_bindings.difference_update(collector.globals)
        collector.imported_names.difference_update(collector.globals)
        rebound_names = collector.other_bindings | collector.imported_names
        return (
            names | collector.names,
            names | rebound_names,
            rebound_names,
            collector.attribute_bindings,
        )

    def _is_shadowed(self, name: str) -> bool:
        return any(name in names for _, names, _, _, _, _ in reversed(self.function_scopes))

    def _is_current_receiver(self, name: str) -> bool:
        for _, local_names, _, receiver_name, rebound_names, _ in reversed(self.function_scopes):
            if name in rebound_names:
                return False
            if receiver_name == name:
                return True
            if name in local_names:
                return False
        return False

    def _resolve_bare_name(self, name: str) -> str | None:
        for scope_name, local_names, shadowing_names, _, _, _ in reversed(self.function_scopes):
            if name in shadowing_names:
                return None
            target = self._target_definition(self.record.module_name, f"{scope_name}.{name}")
            if target:
                return target
            if name in local_names:
                return None
        if name in self.module_assignments:
            return None
        if name in self.module_imports:
            if self.record.definitions.get(name) or name in self.ambiguous_imports:
                return None
            return self.imported_symbols.get(name)
        return self._target_definition(self.record.module_name, name)

    def _resolve_imports(self) -> None:
        package = self.record.package_name
        package_parts = package.split(".") if package else []
        for statement in self.record.tree.body:
            if isinstance(statement, ast.Import):
                for alias in statement.names:
                    target = self._module_for_name(alias.name)
                    if target is None:
                        self.unresolved_imports += 1
                        continue
                    bound_name = alias.asname or alias.name.split(".", 1)[0]
                    if alias.asname:
                        loaded_modules = {alias.name}
                    else:
                        parts = alias.name.split(".")
                        loaded_modules = {
                            ".".join(parts[:index]) for index in range(1, len(parts) + 1)
                        }
                    if bound_name in self.imported_symbols:
                        self.ambiguous_imports.add(bound_name)
                    self.imported_modules.setdefault(bound_name, set()).update(loaded_modules)
                    self._add_edge(
                        "IMPORTS", self.record.module_id, target.module_id, statement,
                        f"import:{alias.name}:{alias.asname or ''}",
                        {"import_name": alias.name, "alias": alias.asname},
                    )
            elif isinstance(statement, ast.ImportFrom):
                if statement.level > len(package_parts):
                    self.unresolved_imports += len(statement.names)
                    continue
                base_parts = (
                    []
                    if statement.level == 0
                    else package_parts[: len(package_parts) - statement.level + 1]
                )
                base_name = ".".join([*base_parts, *([statement.module] if statement.module else [])])
                base_module = self._module_for_name(base_name) if base_name else None
                for alias in statement.names:
                    target_module = base_module
                    target_id: str | None = None
                    if base_module:
                        target_id = self._target_definition(base_name, alias.name)
                        if target_id is None:
                            target_module = self._module_for_name(f"{base_name}.{alias.name}")
                            if target_module:
                                target_id = target_module.module_id
                    if target_id is None:
                        self.unresolved_imports += 1
                        continue
                    bound_name = alias.asname or alias.name
                    if target_module and target_id == target_module.module_id:
                        if bound_name in self.imported_symbols:
                            self.ambiguous_imports.add(bound_name)
                        self.imported_modules.setdefault(bound_name, set()).add(
                            target_module.module_name
                        )
                        edge_props = {"import_name": f"{base_name}.{alias.name}".strip("."), "alias": alias.asname, "relative_level": statement.level}
                    else:
                        if bound_name in self.imported_modules:
                            self.ambiguous_imports.add(bound_name)
                        prior = self.imported_symbols.get(bound_name)
                        if prior and prior != target_id:
                            self.ambiguous_imports.add(bound_name)
                        self.imported_symbols[bound_name] = target_id
                        edge_props = {"import_name": f"{base_name}.{alias.name}".strip("."), "alias": alias.asname, "relative_level": statement.level}
                    destination = target_module.module_id if target_module and target_id == target_module.module_id else target_id
                    self._add_edge(
                        "IMPORTS", self.record.module_id, destination, statement,
                        f"from:{base_name}:{alias.name}:{alias.asname or ''}:{statement.level}",
                        edge_props,
                    )

    def _resolve_call(self, node: ast.Call) -> str | None:
        if isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Call):
            class_name = _dotted_name(node.func.value.func)
            if class_name:
                class_target = self._resolve_symbol_name(class_name)
                if class_target:
                    location = self.definitions_by_id.get(class_target)
                    if location and location[2]["props"]["symbol_kind"] == "class":
                        module, qualified_name, _ = location
                        return self._target_definition(
                            module.module_name, f"{qualified_name}.{node.func.attr}"
                        )
        name = _dotted_name(node.func)
        if not name:
            return None
        return self._resolve_symbol_name(name)

    def _resolve_symbol_name(self, name: str) -> str | None:
        if "." not in name:
            local = self._resolve_bare_name(name)
            if local:
                return local
            if self._is_shadowed(name):
                return None
            return self.imported_symbols.get(name)
        root, *parts = name.split(".")
        suffix = ".".join(parts)
        queried_path = name
        if self._attribute_path_rebound(queried_path):
            return None
        if self.current_class and self._is_current_receiver(root):
            return self._target_definition(self.record.module_name, f"{self.current_class}.{suffix}")
        if self._is_shadowed(root) or root in self.module_assignments or root in self.ambiguous_imports:
            return None
        if root in self.imported_modules:
            if self.record.definitions.get(root):
                return None
            full_name = f"{root}.{suffix}"
            for imported_module in sorted(self.imported_modules[root], key=len, reverse=True):
                if full_name.startswith(f"{imported_module}."):
                    member = full_name[len(imported_module) + 1 :]
                    target = self._resolve_module_member(imported_module, member)
                else:
                    target = self._resolve_module_member(imported_module, suffix)
                if target:
                    return target
        imported_id = self.imported_symbols.get(root)
        if imported_id and suffix:
            location = self.definitions_by_id.get(imported_id)
            if location and location[2]["props"]["symbol_kind"] == "class":
                module, qualified_name, _ = location
                return self._target_definition(module.module_name, f"{qualified_name}.{suffix}")
        if root in self.record.class_names:
            return self._target_definition(self.record.module_name, name)
        return None

    def _attribute_path_rebound(self, queried_path: str) -> bool:
        assigned_paths = [self.module_attribute_assignments]
        assigned_paths.extend(scope[5] for scope in self.function_scopes)
        return any(
            assigned == queried_path or queried_path.startswith(f"{assigned}.")
            for paths in assigned_paths
            for assigned in paths
        )

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        qualified_name = ".".join([*self.scope, node.name])
        definitions = self.record.definitions.get(qualified_name, [])
        definition = next(
            (item for item in definitions if item["props"]["line_start"] == node.lineno),
            None,
        )
        if definition:
            for decorator in node.decorator_list:
                self.visit(decorator)
            for base in node.bases:
                self.visit(base)
            for keyword in node.keywords:
                self.visit(keyword.value)
            prior = self.current_class
            self.current_class = qualified_name
            self.scope.append(node.name)
            self.owner_ids.append(definition["id"])
            for child in node.body:
                self.visit(child)
            self.owner_ids.pop()
            self.scope.pop()
            self.current_class = prior

    def visit_FunctionDef(self, self_node: ast.FunctionDef) -> None:
        self._visit_function(self_node)

    def visit_AsyncFunctionDef(self, self_node: ast.AsyncFunctionDef) -> None:
        self._visit_function(self_node)

    def _visit_function(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        for decorator in node.decorator_list:
            self.visit(decorator)
        for default in [*node.args.defaults, *(value for value in node.args.kw_defaults if value)]:
            self.visit(default)
        if node.returns is not None:
            self.visit(node.returns)
        qualified_name = ".".join([*self.scope, node.name])
        definitions = self.record.definitions.get(qualified_name, [])
        definition = next(
            (item for item in definitions if item["props"]["line_start"] == node.lineno),
            None,
        )
        if definition:
            local_names, shadowing_names, rebound_names, attribute_bindings = self._local_binding_names(node)
            receiver_name = None
            direct_method = (
                self.current_class is not None
                and bool(self.scope)
                and self.scope[-1] == self.current_class
            )
            is_staticmethod = any(
                _dotted_name(decorator) in {"staticmethod", "builtins.staticmethod"}
                for decorator in node.decorator_list
                if isinstance(decorator, ast.expr)
            )
            method_args = [*node.args.posonlyargs, *node.args.args]
            if direct_method and not is_staticmethod and method_args:
                receiver_name = method_args[0].arg
            self.function_scopes.append((
                qualified_name, local_names, shadowing_names, receiver_name,
                rebound_names, attribute_bindings,
            ))
            self.scope.append(node.name)
            self.owner_ids.append(definition["id"])
            for child in node.body:
                self.visit(child)
            self.owner_ids.pop()
            self.scope.pop()
            self.function_scopes.pop()

    def visit_Call(self, node: ast.Call) -> None:
        target = self._resolve_call(node)
        if target:
            name = _dotted_name(node.func) or "call"
            self._add_edge(
                "CALLS", self.owner_ids[-1], target, node, name,
                {"call_name": name, "resolution": "static_unique"},
            )
        else:
            self.unresolved_calls += 1
        self.generic_visit(node)


class _LocalBindings(ast.NodeVisitor):
    """Collect function-local bindings without entering nested scopes."""

    def __init__(self) -> None:
        self.names: set[str] = set()
        self.globals: set[str] = set()
        self.other_bindings: set[str] = set()
        self.imported_names: set[str] = set()
        self.definition_names: set[str] = set()
        self.attribute_bindings: set[str] = set()

    def visit_Name(self, node: ast.Name) -> None:
        if isinstance(node.ctx, ast.Store | ast.Del):
            self.names.add(node.id)
            self.other_bindings.add(node.id)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        if isinstance(node.ctx, ast.Store | ast.Del):
            dotted = _dotted_name(node)
            if dotted:
                self.attribute_bindings.add(dotted)
        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self.names.add(node.name)
        self.definition_names.add(node.name)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self.names.add(node.name)
        self.definition_names.add(node.name)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self.names.add(node.name)
        self.definition_names.add(node.name)

    def visit_Lambda(self, node: ast.Lambda) -> None:
        return

    def visit_Global(self, node: ast.Global) -> None:
        self.globals.update(node.names)

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            bound_name = alias.asname or alias.name.split(".", 1)[0]
            self.names.add(bound_name)
            self.imported_names.add(bound_name)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        for alias in node.names:
            bound_name = alias.asname or alias.name
            self.names.add(bound_name)
            self.imported_names.add(bound_name)

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        if node.name:
            self.names.add(node.name)
            self.other_bindings.add(node.name)
        if node.type:
            self.visit(node.type)
        for child in node.body:
            self.visit(child)

    def visit_MatchAs(self, node: ast.MatchAs) -> None:
        if node.name:
            self.names.add(node.name)
            self.other_bindings.add(node.name)
        if node.pattern:
            self.visit(node.pattern)

    def visit_MatchStar(self, node: ast.MatchStar) -> None:
        if node.name:
            self.names.add(node.name)
            self.other_bindings.add(node.name)

    def visit_MatchMapping(self, node: ast.MatchMapping) -> None:
        if node.rest:
            self.names.add(node.rest)
            self.other_bindings.add(node.rest)
        for pattern in node.patterns:
            self.visit(pattern)


def scan_python_sources(
    repo: Path,
    *,
    namespace: str,
    skip_paths: set[str] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Build deterministic ACG JSONL records from tracked Python source files.

    The scanner reads the working tree. It does not import or execute source.
    ``skip_paths`` is for callers that already report deleted files separately.
    """
    if not isinstance(namespace, str) or not namespace.strip():
        raise SourceScanError("namespace must be a non-empty string")
    root, head, dirty, paths = _repo_metadata(repo)
    excluded = skip_paths or set()
    if any(not isinstance(path, str) or not path for path in excluded):
        raise SourceScanError("skip_paths must contain non-empty repository-relative paths")
    paths = [path for path in paths if path not in excluded]
    total_bytes = 0
    records: list[_FileRecord] = []
    for path in paths:
        content = _read_tracked_file(root, path)
        total_bytes += len(content)
        if total_bytes > MAX_TOTAL_SOURCE_BYTES:
            raise SourceScanError(f"tracked Python source exceeds {MAX_TOTAL_SOURCE_BYTES} total bytes")
        try:
            text = content.decode("utf-8", errors="strict")
        except UnicodeDecodeError as exc:
            raise SourceScanError(f"invalid UTF-8 in {path} at byte {exc.start}") from exc
        try:
            tree = ast.parse(text, filename=path, type_comments=True)
        except (SyntaxError, ValueError, RecursionError) as exc:
            line = getattr(exc, "lineno", None)
            location = f" line {line}" if line else ""
            raise SourceScanError(f"cannot parse {path}{location}: {exc.__class__.__name__}") from exc
        module_name = _module_name(path)
        is_package_initializer = PurePosixPath(path).name == "__init__.py"
        package_name = module_name if is_package_initializer else module_name.rpartition(".")[0]
        records.append(_FileRecord(
            path=path,
            module_name=module_name,
            package_name=package_name,
            content=content,
            tree=tree,
            content_hash=hashlib.sha256(content).hexdigest(),
            module_id=f"code:module:{path}",
        ))

    if len({record.module_name for record in records}) != len(records):
        raise SourceScanError("two tracked Python files map to the same module name")
    modules = {record.module_name: record for record in records}
    scan_state = "dirty_worktree" if dirty else "clean_worktree"
    all_nodes: list[dict[str, Any]] = []
    all_edges: list[dict[str, Any]] = []
    for record in records:
        all_nodes.append({
            "record_type": "node",
            "id": record.module_id,
            "namespace": namespace,
            "kind": "entity",
            "label": f"module {record.module_name}",
            "props": {
                "symbol_kind": "module",
                "module": record.module_name,
                "path": record.path,
                "line_start": 1,
                "line_end": max(1, record.content.count(b"\n") + (not record.content.endswith(b"\n"))),
                "content_sha256": record.content_hash,
                "git_head": head,
                "scan_state": scan_state,
            },
        })
        definitions = _Definitions(record, head, scan_state)
        definitions.visit(record.tree)
        for node in record.nodes:
            node["namespace"] = namespace
        all_nodes.extend(record.nodes)
        for src_id, dst_id, rel_type, ast_node, detail in definitions.edges:
            line = getattr(ast_node, "lineno", 1)
            column = getattr(ast_node, "col_offset", 0)
            all_edges.append({
                "record_type": "edge",
                "id": _edge_id(rel_type, src_id, dst_id, record.path, line, column, detail),
                "namespace": namespace,
                "src_id": src_id,
                "dst_id": dst_id,
                "rel_type": rel_type,
                "props": {
                    "path": record.path,
                    "line": line,
                    "column": column,
                    "qualified_name": detail,
                    "evidence_class": "EXTRACTED",
                },
            })

    definitions_by_id = {
        definition["id"]: (record, qualified_name, definition)
        for record in records
        for qualified_name, definitions in record.definitions.items()
        for definition in definitions
    }
    unresolved_calls = 0
    unresolved_imports = 0
    for record in records:
        relationships = _Relationships(record, modules, definitions_by_id)
        relationships._resolve_imports()
        relationships.visit(record.tree)
        for edge in relationships.edges:
            edge["namespace"] = namespace
        all_edges.extend(relationships.edges)
        unresolved_calls += relationships.unresolved_calls
        unresolved_imports += relationships.unresolved_imports

    all_nodes.sort(key=lambda row: row["id"])
    all_edges.sort(key=lambda row: row["id"])
    output = [*all_nodes, *all_edges]
    for row in output:
        encoded = json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        if len(encoded) > MAX_JSONL_LINE_BYTES:
            raise SourceScanError(
                f"generated graph record exceeds {MAX_JSONL_LINE_BYTES} bytes: {row['id']}"
            )
        props = row.get("props", {})
        if len(json.dumps(props, sort_keys=True).encode("utf-8")) > MAX_GRAPH_PROPS_BYTES:
            raise SourceScanError(f"generated graph properties exceed {MAX_GRAPH_PROPS_BYTES} bytes: {row['id']}")
    summary = {
        "files": len(records),
        "nodes": len(all_nodes),
        "edges": len(all_edges),
        "unresolved_calls": unresolved_calls,
        "unresolved_imports": unresolved_imports,
        "git_head": head,
        "scan_state": scan_state,
        "repo_root": str(root),
    }
    return output, summary


def write_jsonl_atomic(path: Path, rows: list[dict[str, Any]]) -> None:
    """Write complete JSONL output by replacing the destination atomically."""
    destination = path.expanduser().absolute()
    if not destination.parent.is_dir():
        raise SourceScanError(f"output directory does not exist: {destination.parent}")
    temporary_path: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=destination.parent,
            prefix=f".{destination.name}.", suffix=".tmp", delete=False,
        ) as temporary:
            temporary_path = temporary.name
            for row in rows:
                temporary.write(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")))
                temporary.write("\n")
            temporary.flush()
            os.fsync(temporary.fileno())
        os.replace(temporary_path, destination)
    except OSError as exc:
        if temporary_path:
            try:
                os.unlink(temporary_path)
            except OSError:
                pass
        raise SourceScanError(f"cannot write source graph {destination}: {exc}") from exc
