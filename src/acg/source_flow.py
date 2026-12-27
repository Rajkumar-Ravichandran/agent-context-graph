"""Deterministic, conservative Python source-to-sink flow checks."""

from __future__ import annotations

import ast
import hashlib
import json
import os
import secrets
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .source_scan import (
    MAX_SOURCE_FILE_BYTES,
    MAX_SOURCE_FILES,
    MAX_TOTAL_SOURCE_BYTES,
    SourceScanError,
    _dotted_name,
    _read_tracked_file,
    _repo_metadata,
)

MAX_RULE_FILE_BYTES = 128_000
MAX_FLOW_STEPS = 250_000
MAX_CALL_DEPTH = 16
MAX_TRACE_STEPS = 24
MAX_FINDINGS = 10_000
MAX_FLOW_REPORT_BYTES = 32_000_000


class SourceFlowError(ValueError):
    """Rules or source code could not be analyzed within defined limits."""


@dataclass
class FlowOutputTarget:
    """A report destination bound to an already-open parent directory."""

    parent_fd: int
    name: str
    path: Path

    def close(self) -> None:
        if self.parent_fd >= 0:
            os.close(self.parent_fd)
            self.parent_fd = -1

    def __enter__(self) -> FlowOutputTarget:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()


@dataclass(frozen=True, order=True)
class _Source:
    rule_id: str
    call: str
    path: str
    line: int


@dataclass(frozen=True, order=True)
class _Step:
    kind: str
    symbol: str
    path: str
    line: int


@dataclass(frozen=True)
class _Trace:
    steps: tuple[_Step, ...] = ()
    truncated: bool = False


_Flow = dict[_Source, _Trace]


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise SourceFlowError(f"duplicate rule key: {key}")
        result[key] = value
    return result


def _valid_call_name(value: Any) -> bool:
    return (
        isinstance(value, str)
        and bool(value)
        and all(part.isidentifier() for part in value.split("."))
    )


def _load_rules(path: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    try:
        metadata = path.lstat()
        if not stat.S_ISREG(metadata.st_mode) or metadata.st_size > MAX_RULE_FILE_BYTES:
            raise SourceFlowError(
                "rule file must be a regular file within the size limit"
            )
        raw = path.read_bytes()
        if len(raw) > MAX_RULE_FILE_BYTES:
            raise SourceFlowError("rule file exceeds the size limit")
        text = raw.decode("utf-8", errors="strict")
        config = json.loads(text, object_pairs_hook=_reject_duplicate_keys)
    except SourceFlowError:
        raise
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, RecursionError) as exc:
        raise SourceFlowError(f"cannot read JSON rules: {exc}") from exc
    if not isinstance(config, dict) or config.get("schema_version") != 1:
        raise SourceFlowError("rules must be an object with schema_version 1")
    sources = config.get("sources")
    sinks = config.get("sinks")
    if (
        not isinstance(sources, list)
        or not isinstance(sinks, list)
        or not sources
        or not sinks
    ):
        raise SourceFlowError("rules must contain non-empty sources and sinks arrays")

    seen: set[str] = set()
    for kind, entries in (("source", sources), ("sink", sinks)):
        for entry in entries:
            if not isinstance(entry, dict):
                raise SourceFlowError(f"each {kind} rule must be an object")
            rule_id = entry.get("id")
            call = entry.get("call")
            if (
                not isinstance(rule_id, str)
                or not rule_id.strip()
                or not _valid_call_name(call)
            ):
                raise SourceFlowError(
                    f"each {kind} rule needs a non-empty id and dotted call name"
                )
            if rule_id in seen:
                raise SourceFlowError(
                    f"rule id must be unique across sources and sinks: {rule_id}"
                )
            seen.add(rule_id)
            if kind == "sink":
                arguments = entry.get("arguments", [])
                keywords = entry.get("keywords", [])
                if (
                    not isinstance(arguments, list)
                    or any(
                        type(index) is not int or index < 0 or index > 63
                        for index in arguments
                    )
                    or len(set(arguments)) != len(arguments)
                    or not isinstance(keywords, list)
                    or any(
                        not isinstance(key, str) or not key.isidentifier()
                        for key in keywords
                    )
                    or len(set(keywords)) != len(keywords)
                    or not arguments
                    and not keywords
                ):
                    raise SourceFlowError(
                        f"sink rule {rule_id} needs unique positional indexes or keyword names"
                    )
    return sources, sinks


def _merge(*values: _Flow) -> _Flow:
    merged: _Flow = {}
    for value in values:
        for source, trace in value.items():
            prior = merged.get(source)
            if prior is None or (len(trace.steps), trace.steps) < (
                len(prior.steps),
                prior.steps,
            ):
                merged[source] = trace
    return merged


def _append(value: _Flow, step: _Step) -> _Flow:
    result: _Flow = {}
    for source, trace in value.items():
        steps = (*trace.steps, step)
        truncated = trace.truncated
        if len(steps) > MAX_TRACE_STEPS:
            steps = (*steps[: MAX_TRACE_STEPS // 2], *steps[-(MAX_TRACE_STEPS // 2) :])
            truncated = True
        result[source] = _Trace(steps, truncated)
    return result


def _target_names(node: ast.expr) -> list[str]:
    if isinstance(node, ast.Name):
        return [node.id]
    if isinstance(node, (ast.Tuple, ast.List)):
        return [name for item in node.elts for name in _target_names(item)]
    return []


def _pattern_names(pattern: ast.pattern) -> set[str]:
    names: set[str] = set()
    if isinstance(pattern, (ast.MatchAs, ast.MatchStar)) and pattern.name not in {
        None,
        "_",
    }:
        names.add(pattern.name)
    if isinstance(pattern, ast.MatchMapping) and pattern.rest not in {None, "_"}:
        names.add(pattern.rest)
    for child in ast.iter_child_nodes(pattern):
        if isinstance(child, ast.pattern):
            names.update(_pattern_names(child))
    return names


def _is_irrefutable_pattern(pattern: ast.pattern) -> bool:
    if isinstance(pattern, ast.MatchAs):
        return pattern.pattern is None or _is_irrefutable_pattern(pattern.pattern)
    if isinstance(pattern, ast.MatchOr):
        return any(_is_irrefutable_pattern(child) for child in pattern.patterns)
    return False


class _FileFlow:
    def __init__(
        self,
        path: str,
        tree: ast.Module,
        source_rules: list[dict[str, Any]],
        sink_rules: list[dict[str, Any]],
        findings: dict[str, dict[str, Any]],
        budget: list[int],
        stats: dict[str, int],
    ) -> None:
        self.path = path
        self.tree = tree
        self.sources: dict[str, list[dict[str, Any]]] = {}
        self.sinks: dict[str, list[dict[str, Any]]] = {}
        for rule in source_rules:
            self.sources.setdefault(rule["call"], []).append(rule)
        for rule in sink_rules:
            self.sinks.setdefault(rule["call"], []).append(rule)
        self.findings = findings
        self.budget = budget
        self.stats = stats
        self.function_definitions = [
            node
            for node in ast.walk(tree)
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]
        self.functions = {
            node.name: node
            for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
        self.ambiguous_functions = {
            name
            for name in self.functions
            if sum(
                1
                for node in tree.body
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                and node.name == name
            )
            > 1
        }
        for name in self.ambiguous_functions:
            self.functions.pop(name, None)
        source_reachable = self._source_reachability()
        self.function_has_source = {
            name: source_reachable[name] for name in self.functions
        }
        self.ambiguous_has_source = {
            name: source_reachable[name] for name in self.ambiguous_functions
        }
        self.default_flows: dict[tuple[str, str], _Flow] = {}
        self.call_stack: list[str] = []

    def _called_functions(
        self, node: ast.FunctionDef | ast.AsyncFunctionDef
    ) -> set[str]:
        class LocalCallFinder(ast.NodeVisitor):
            def __init__(self) -> None:
                self.calls: set[str] = set()

            def visit_Call(self, call: ast.Call) -> None:
                if isinstance(call.func, ast.Name):
                    self.calls.add(call.func.id)
                self.generic_visit(call)

            def visit_FunctionDef(self, nested: ast.FunctionDef) -> None:
                return

            def visit_AsyncFunctionDef(self, nested: ast.AsyncFunctionDef) -> None:
                return

            def visit_Lambda(self, nested: ast.Lambda) -> None:
                return

            def visit_ClassDef(self, nested: ast.ClassDef) -> None:
                return

        finder = LocalCallFinder()
        for default in [*node.args.defaults, *node.args.kw_defaults]:
            if default is not None:
                finder.visit(default)
        for statement in node.body:
            finder.visit(statement)
        return finder.calls

    def _source_reachability(self) -> dict[str, bool]:
        definitions: dict[str, list[ast.FunctionDef | ast.AsyncFunctionDef]] = {}
        for node in self.tree.body:
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            definitions.setdefault(node.name, []).append(node)
        reachable = {
            name: any(self._contains_source(node) for node in nodes)
            for name, nodes in definitions.items()
        }
        calls = {
            name: set().union(*(self._called_functions(node) for node in nodes))
            for name, nodes in definitions.items()
        }
        changed = True
        while changed:
            changed = False
            for name, callees in calls.items():
                if not reachable[name] and any(
                    reachable.get(callee, False) for callee in callees
                ):
                    reachable[name] = True
                    changed = True
        return reachable

    def _contains_source(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
        source_calls = set(self.sources)

        class SourceFinder(ast.NodeVisitor):
            def __init__(self) -> None:
                self.found = False

            found = False

            def visit_Call(self, call: ast.Call) -> None:
                if _dotted_name(call.func) in source_calls:
                    self.found = True
                self.generic_visit(call)

            def visit_FunctionDef(self, nested: ast.FunctionDef) -> None:
                return

            def visit_AsyncFunctionDef(self, nested: ast.AsyncFunctionDef) -> None:
                return

            def visit_Lambda(self, nested: ast.Lambda) -> None:
                return

            def visit_ClassDef(self, nested: ast.ClassDef) -> None:
                return

        finder = SourceFinder()
        for default in [*node.args.defaults, *node.args.kw_defaults]:
            if default is not None:
                finder.visit(default)
        for statement in node.body:
            finder.visit(statement)
        return finder.found

    def _tick(self) -> None:
        self.budget[0] += 1
        if self.budget[0] > MAX_FLOW_STEPS:
            raise SourceFlowError(
                f"analysis exceeds {MAX_FLOW_STEPS} expression and statement steps"
            )

    def _record_sink(
        self,
        rule: dict[str, Any],
        call: ast.Call,
        value: _Flow,
        *,
        argument: int | None = None,
        keyword: str | None = None,
        uncertain: bool = False,
    ) -> None:
        for source, trace in sorted(value.items()):
            sink = {
                "rule_id": rule["id"],
                "call": rule["call"],
                "path": self.path,
                "line": call.lineno,
                **(
                    {"argument": argument}
                    if argument is not None
                    else {"keyword": keyword}
                ),
                "argument_uncertain": uncertain,
            }
            source_data = {
                "rule_id": source.rule_id,
                "call": source.call,
                "path": source.path,
                "line": source.line,
            }
            via = [step.__dict__ for step in trace.steps]
            identity = json.dumps(
                [source_data, sink, via, trace.truncated],
                sort_keys=True,
                separators=(",", ":"),
            )
            finding_id = "flow:" + hashlib.sha256(identity.encode("utf-8")).hexdigest()
            self.findings[finding_id] = {
                "id": finding_id,
                "source": source_data,
                "sink": sink,
                "via": via,
                "trace_truncated": trace.truncated,
            }
            if len(self.findings) > MAX_FINDINGS:
                raise SourceFlowError(f"finding count exceeds {MAX_FINDINGS}")

    def _eval(
        self,
        node: ast.expr | None,
        env: dict[str, _Flow],
        exception_states: list[dict[str, _Flow]] | None = None,
    ) -> _Flow:
        if exception_states is not None:
            exception_states.append(dict(env))
        self._tick()
        if node is None:
            return {}
        if isinstance(node, ast.Name):
            return env.get(node.id, {})
        if isinstance(node, ast.NamedExpr):
            value = self._eval(node.value, env, exception_states)
            for name in _target_names(node.target):
                env[name] = _append(
                    value, _Step("assign", name, self.path, node.lineno)
                )
            return value
        if isinstance(node, ast.Call):
            call_name = _dotted_name(node.func)
            args: list[_Flow] = []
            unknown_positional: _Flow = {}
            has_starred_argument = False
            known_prefix_count = 0
            for arg in node.args:
                if isinstance(arg, ast.Starred):
                    if not has_starred_argument:
                        known_prefix_count = len(args)
                    has_starred_argument = True
                    unknown_positional = _merge(
                        unknown_positional,
                        self._eval(arg.value, env, exception_states),
                    )
                else:
                    value = self._eval(arg, env, exception_states)
                    args.append(value)
                    if has_starred_argument:
                        unknown_positional = _merge(unknown_positional, value)
            if not has_starred_argument:
                known_prefix_count = len(args)
            receiver = (
                self._eval(node.func.value, env, exception_states)
                if isinstance(node.func, ast.Attribute)
                else {}
            )
            keyword_values: dict[str, _Flow] = {}
            expanded_keywords: _Flow = {}
            for keyword in node.keywords:
                value = self._eval(keyword.value, env, exception_states)
                if keyword.arg is None:
                    expanded_keywords = _merge(expanded_keywords, value)
                else:
                    keyword_values[keyword.arg] = value
            result: _Flow = {}
            if call_name:
                for rule in self.sinks.get(call_name, []):
                    for index in rule.get("arguments", []):
                        if index < known_prefix_count:
                            self._record_sink(rule, node, args[index], argument=index)
                        elif unknown_positional:
                            self.stats["uncertain_argument_expansions"] += 1
                            self._record_sink(
                                rule,
                                node,
                                unknown_positional,
                                argument=index,
                                uncertain=True,
                            )
                    for key in rule.get("keywords", []):
                        if key in keyword_values:
                            self._record_sink(
                                rule, node, keyword_values[key], keyword=key
                            )
                        if expanded_keywords:
                            self.stats["uncertain_argument_expansions"] += 1
                            self._record_sink(
                                rule,
                                node,
                                expanded_keywords,
                                keyword=key,
                                uncertain=True,
                            )
                for rule in self.sources.get(call_name, []):
                    source = _Source(rule["id"], call_name, self.path, node.lineno)
                    result[source] = _Trace()
                passed = _merge(
                    *args,
                    unknown_positional,
                    *keyword_values.values(),
                    expanded_keywords,
                )
                if (
                    isinstance(node.func, ast.Name)
                    and call_name in self.functions
                    and call_name not in self.ambiguous_functions
                ):
                    has_default_flow = any(
                        flow
                        for (function_name, _), flow in self.default_flows.items()
                        if function_name == call_name
                    )
                    if (
                        passed
                        or self.function_has_source[call_name]
                        or has_default_flow
                    ):
                        positional = [
                            _append(
                                value, _Step("call", call_name, self.path, node.lineno)
                            )
                            for value in args
                        ]
                        named = {
                            key: _append(
                                value, _Step("call", call_name, self.path, node.lineno)
                            )
                            for key, value in keyword_values.items()
                        }
                        spread = _append(
                            unknown_positional,
                            _Step("call", call_name, self.path, node.lineno),
                        )
                        extra_named = _append(
                            expanded_keywords,
                            _Step("call", call_name, self.path, node.lineno),
                        )
                        if unknown_positional or expanded_keywords:
                            self.stats["uncertain_argument_expansions"] += 1
                        result = _merge(
                            result,
                            self._invoke(
                                call_name,
                                positional,
                                named,
                                known_prefix_count,
                                spread,
                                extra_named,
                            ),
                        )
                    else:
                        result = _merge(
                            result,
                            receiver,
                            *args,
                            unknown_positional,
                            *keyword_values.values(),
                            expanded_keywords,
                        )
                elif (
                    isinstance(node.func, ast.Name)
                    and call_name in self.ambiguous_functions
                ):
                    if passed or self.ambiguous_has_source.get(call_name, False):
                        self.stats["ambiguous_function_calls"] += 1
                    result = _merge(
                        result,
                        receiver,
                        *args,
                        unknown_positional,
                        *keyword_values.values(),
                        expanded_keywords,
                    )
                else:
                    result = _merge(
                        result,
                        receiver,
                        *args,
                        unknown_positional,
                        *keyword_values.values(),
                        expanded_keywords,
                    )
            else:
                result = _merge(
                    receiver,
                    *args,
                    unknown_positional,
                    *keyword_values.values(),
                    expanded_keywords,
                )
            return result
        return _merge(
            *(
                self._eval(child, env, exception_states)
                for child in ast.iter_child_nodes(node)
                if isinstance(child, ast.expr)
            )
        )

    def _invoke(
        self,
        name: str,
        positional: list[_Flow],
        named: dict[str, _Flow],
        known_prefix_count: int,
        unknown_positional: _Flow,
        expanded_keywords: _Flow,
    ) -> _Flow:
        if name in self.call_stack:
            self.stats["recursive_calls_skipped"] += 1
            return _merge(
                *positional, unknown_positional, *named.values(), expanded_keywords
            )
        if len(self.call_stack) >= MAX_CALL_DEPTH:
            self.stats["call_depth_limits"] += 1
            return _merge(
                *positional, unknown_positional, *named.values(), expanded_keywords
            )
        function = self.functions[name]
        self.call_stack.append(name)
        env: dict[str, _Flow] = {}
        parameters = [*function.args.posonlyargs, *function.args.args]
        positional_only_count = len(function.args.posonlyargs)
        defaults_start = len(parameters) - len(function.args.defaults)
        for index, parameter in enumerate(parameters):
            if index < known_prefix_count and index < len(positional):
                env[parameter.arg] = positional[index]
            elif unknown_positional:
                env[parameter.arg] = _merge(
                    unknown_positional,
                    named.get(parameter.arg, {})
                    if index >= positional_only_count
                    else {},
                )
            elif index >= positional_only_count and parameter.arg in named:
                env[parameter.arg] = _merge(named[parameter.arg], expanded_keywords)
            elif expanded_keywords and parameter in function.args.args:
                env[parameter.arg] = expanded_keywords
            elif index >= defaults_start:
                default = function.args.defaults[index - defaults_start]
                default_flow = self.default_flows.get((name, parameter.arg))
                env[parameter.arg] = _append(
                    default_flow
                    if default_flow is not None
                    else self._eval(default, {}),
                    _Step("call", name, self.path, function.lineno),
                )
        consumed_names = {parameter.arg for parameter in function.args.args}
        for parameter in function.args.kwonlyargs:
            if parameter.arg in named:
                env[parameter.arg] = _merge(named[parameter.arg], expanded_keywords)
                consumed_names.add(parameter.arg)
            elif expanded_keywords:
                env[parameter.arg] = expanded_keywords
            else:
                index = function.args.kwonlyargs.index(parameter)
                default = function.args.kw_defaults[index]
                if default is not None:
                    default_flow = self.default_flows.get((name, parameter.arg))
                    env[parameter.arg] = _append(
                        default_flow
                        if default_flow is not None
                        else self._eval(default, {}),
                        _Step("call", name, self.path, function.lineno),
                    )
        if function.args.vararg:
            extras = positional[len(parameters) :]
            env[function.args.vararg.arg] = _merge(*extras, unknown_positional)
        if function.args.kwarg:
            extras_named = [
                value for key, value in named.items() if key not in consumed_names
            ]
            env[function.args.kwarg.arg] = _merge(*extras_named, expanded_keywords)
        _, returns, _ = self._statements(function.body, env)
        self.call_stack.pop()
        self.stats["function_invocations"] += 1
        return returns

    def _statements(
        self,
        statements: list[ast.stmt],
        initial: dict[str, _Flow],
        exception_states: list[dict[str, _Flow]] | None = None,
    ) -> tuple[dict[str, _Flow], _Flow, bool]:
        env = dict(initial)
        returned: _Flow = {}
        for statement in statements:
            if exception_states is not None and not isinstance(
                statement, (ast.Try, getattr(ast, "TryStar", ast.Try))
            ):
                exception_states.append(dict(env))
            self._tick()
            if isinstance(
                statement, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
            ):
                if (
                    isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and self.functions.get(statement.name) is statement
                ):
                    parameters = [*statement.args.posonlyargs, *statement.args.args]
                    defaults_start = len(parameters) - len(statement.args.defaults)
                    for index, default in enumerate(statement.args.defaults):
                        parameter = parameters[defaults_start + index]
                        self.default_flows[(statement.name, parameter.arg)] = (
                            self._eval(default, env, exception_states)
                        )
                    for index, (parameter, default) in enumerate(
                        zip(statement.args.kwonlyargs, statement.args.kw_defaults)
                    ):
                        if default is not None:
                            self.default_flows[(statement.name, parameter.arg)] = (
                                self._eval(default, env, exception_states)
                            )
                continue
            if isinstance(statement, ast.Assign):
                value = self._eval(statement.value, env, exception_states)
                for target in statement.targets:
                    for name in _target_names(target):
                        env[name] = _append(
                            value, _Step("assign", name, self.path, statement.lineno)
                        )
                    if not _target_names(target):
                        self._eval(target, env, exception_states)
            elif isinstance(statement, ast.AnnAssign):
                if statement.value is not None:
                    value = self._eval(statement.value, env, exception_states)
                    names = _target_names(statement.target)
                    for name in names:
                        env[name] = _append(
                            value, _Step("assign", name, self.path, statement.lineno)
                        )
                    if not names:
                        self._eval(statement.target, env, exception_states)
            elif isinstance(statement, ast.Delete):
                for target in statement.targets:
                    for name in _target_names(target):
                        env.pop(name, None)
            elif isinstance(statement, ast.AugAssign):
                value = _merge(
                    self._eval(statement.target, env, exception_states),
                    self._eval(statement.value, env, exception_states),
                )
                for name in _target_names(statement.target):
                    env[name] = _append(
                        value, _Step("assign", name, self.path, statement.lineno)
                    )
            elif isinstance(statement, ast.Expr):
                self._eval(statement.value, env, exception_states)
            elif isinstance(statement, ast.Return):
                returned = _merge(
                    returned, self._eval(statement.value, env, exception_states)
                )
                return env, returned, False
            elif isinstance(statement, ast.Raise):
                self._eval(statement.exc, env, exception_states)
                self._eval(statement.cause, env, exception_states)
                return env, returned, False
            elif isinstance(statement, (ast.Break, ast.Continue)):
                return env, returned, False
            elif isinstance(statement, ast.If):
                self._eval(statement.test, env, exception_states)
                left_env, left_returned, left_normal = self._statements(
                    statement.body, dict(env), exception_states
                )
                right_env, right_returned, right_normal = self._statements(
                    statement.orelse, dict(env), exception_states
                )
                returned = _merge(returned, left_returned, right_returned)
                normal_branches = [
                    branch
                    for branch, normal in (
                        (left_env, left_normal),
                        (right_env, right_normal),
                    )
                    if normal
                ]
                if not normal_branches:
                    return env, returned, False
                names = set(env).union(*(set(branch) for branch in normal_branches))
                env = {
                    name: _merge(
                        *(
                            branch.get(name, env.get(name, {}))
                            for branch in normal_branches
                        )
                    )
                    for name in names
                }
            elif isinstance(statement, (ast.For, ast.AsyncFor, ast.While)):
                if isinstance(statement, ast.While):
                    self._eval(statement.test, env, exception_states)
                    iterable_value: _Flow = {}
                else:
                    iterable_value = self._eval(statement.iter, env, exception_states)
                loop_env = dict(env)
                target = (
                    statement.target
                    if isinstance(statement, (ast.For, ast.AsyncFor))
                    else None
                )
                if target is not None:
                    for name in _target_names(target):
                        loop_env[name] = iterable_value
                body_env, body_returned, _ = self._statements(
                    statement.body, loop_env, exception_states
                )
                else_env, else_returned, _ = self._statements(
                    statement.orelse, dict(env), exception_states
                )
                env = {
                    name: _merge(
                        env.get(name, {}),
                        body_env.get(name, {}),
                        else_env.get(name, {}),
                    )
                    for name in env.keys() | body_env.keys() | else_env.keys()
                }
                returned = _merge(returned, body_returned, else_returned)
            elif isinstance(statement, (ast.With, ast.AsyncWith)):
                for item in statement.items:
                    value = self._eval(item.context_expr, env, exception_states)
                    if item.optional_vars:
                        for name in _target_names(item.optional_vars):
                            env[name] = value
                env, block_returned, body_normal = self._statements(
                    statement.body, env, exception_states
                )
                returned = _merge(returned, block_returned)
                if not body_normal:
                    return env, returned, False
            elif isinstance(statement, (ast.Try, getattr(ast, "TryStar", ast.Try))):
                try_exception_states: list[dict[str, _Flow]] = []
                try_env, try_returned, try_normal = self._statements(
                    statement.body, dict(env), try_exception_states
                )
                if exception_states is not None:
                    if statement.handlers and any(
                        handler.type is not None for handler in statement.handlers
                    ):
                        self.stats["typed_nested_exception_handlers"] += 1
                    else:
                        exception_states.extend(try_exception_states)
                paths: list[tuple[dict[str, _Flow], _Flow, bool]] = []
                if try_normal:
                    normal_env, normal_returned, normal_after_else = self._statements(
                        statement.orelse, try_env, exception_states
                    )
                    paths.append((normal_env, normal_returned, normal_after_else))
                else:
                    paths.append((try_env, {}, False))
                returned = _merge(returned, try_returned)
                for handler in statement.handlers:
                    possible_exception_env = self._join_envs(try_exception_states)
                    if handler.name is not None:
                        possible_exception_env.pop(handler.name, None)
                    handler_exception_states: list[dict[str, _Flow]] = []
                    handler_body_env, handler_returned, handler_normal = (
                        self._statements(
                            handler.body,
                            possible_exception_env,
                            handler_exception_states,
                        )
                    )
                    if handler.name is not None:
                        handler_body_env.pop(handler.name, None)
                        for state in handler_exception_states:
                            state.pop(handler.name, None)
                    if exception_states is not None:
                        exception_states.extend(handler_exception_states)
                    paths.append((handler_body_env, handler_returned, handler_normal))
                normal_paths: list[dict[str, _Flow]] = []
                for branch_env, branch_returned, branch_normal in paths:
                    returned = _merge(returned, branch_returned)
                    final_env, final_returned, final_normal = self._statements(
                        statement.finalbody, branch_env, exception_states
                    )
                    returned = _merge(returned, final_returned)
                    if branch_normal and final_normal:
                        normal_paths.append(final_env)
                if not normal_paths:
                    return env, returned, False
                env = self._join_envs(normal_paths)
            elif isinstance(statement, ast.Match):
                subject_value = self._eval(statement.subject, env, exception_states)
                branches: list[tuple[dict[str, _Flow], _Flow, bool]] = []
                exhaustive = False
                for case in statement.cases:
                    branch_env = dict(env)
                    for name in _pattern_names(case.pattern):
                        branch_env[name] = subject_value
                    if case.guard is not None:
                        self._eval(case.guard, branch_env, exception_states)
                    branches.append(
                        self._statements(case.body, branch_env, exception_states)
                    )
                    if case.guard is None and _is_irrefutable_pattern(case.pattern):
                        exhaustive = True
                        break
                if branches:
                    normal_branches = [
                        branch_env for branch_env, _, normal in branches if normal
                    ]
                    if not exhaustive:
                        normal_branches.append(dict(env))
                    returned = _merge(
                        returned,
                        *(branch_returned for _, branch_returned, _ in branches),
                    )
                    if not normal_branches:
                        return env, returned, False
                    env = self._join_envs(normal_branches)
            else:
                for child in ast.iter_child_nodes(statement):
                    if isinstance(child, ast.expr):
                        self._eval(child, env, exception_states)
        return env, returned, True

    @staticmethod
    def _join_envs(
        branches: list[dict[str, _Flow]], fallback: dict[str, _Flow] | None = None
    ) -> dict[str, _Flow]:
        fallback = fallback or {}
        names = set(fallback).union(*(set(branch) for branch in branches))
        return {
            name: _merge(
                *(branch.get(name, fallback.get(name, {})) for branch in branches)
            )
            for name in names
        }

    def run(self) -> None:
        self._statements(self.tree.body, {})
        for function in self.function_definitions:
            self._statements(function.body, {})


def scan_python_flows(repo: Path, rules_path: Path) -> dict[str, Any]:
    """Find configured source-to-sink flows in tracked Python files.

    The analysis is static and conservative. It does not import or execute project code.
    """
    sources, sinks = _load_rules(rules_path.expanduser())
    try:
        root, head, dirty, paths = _repo_metadata(repo)
        records: list[tuple[str, ast.Module, int]] = []
        total_bytes = 0
        for relative_path in paths:
            content = _read_tracked_file(root, relative_path)
            total_bytes += len(content)
            if total_bytes > MAX_TOTAL_SOURCE_BYTES:
                raise SourceFlowError(
                    f"tracked Python source exceeds {MAX_TOTAL_SOURCE_BYTES} total bytes"
                )
            try:
                text = content.decode("utf-8", errors="strict")
                tree = ast.parse(text, filename=relative_path, type_comments=True)
            except (UnicodeDecodeError, SyntaxError, ValueError, RecursionError) as exc:
                line = getattr(exc, "lineno", None)
                where = f" line {line}" if line else ""
                raise SourceFlowError(
                    f"cannot parse {relative_path}{where}: {exc.__class__.__name__}"
                ) from exc
            records.append((relative_path, tree, len(content)))
    except SourceScanError as exc:
        raise SourceFlowError(str(exc)) from exc

    findings: dict[str, dict[str, Any]] = {}
    budget = [0]
    stats = {
        "files": len(records),
        "functions_analyzed": 0,
        "function_invocations": 0,
        "recursive_calls_skipped": 0,
        "call_depth_limits": 0,
        "uncertain_argument_expansions": 0,
        "ambiguous_function_calls": 0,
        "typed_nested_exception_handlers": 0,
    }
    for relative_path, tree, _ in records:
        analyzer = _FileFlow(
            relative_path, tree, sources, sinks, findings, budget, stats
        )
        stats["functions_analyzed"] += len(analyzer.function_definitions) + 1
        analyzer.run()
    ordered = sorted(
        findings.values(),
        key=lambda row: (
            row["sink"]["path"],
            row["sink"]["line"],
            row["source"]["path"],
            row["source"]["line"],
            row["id"],
        ),
    )
    incomplete_reasons = []
    if stats["recursive_calls_skipped"]:
        incomplete_reasons.append("recursive calls were not expanded")
    if stats["call_depth_limits"]:
        incomplete_reasons.append("maximum local call depth was reached")
    if stats["uncertain_argument_expansions"]:
        incomplete_reasons.append(
            "tainted starred or mapping arguments had unknown positions"
        )
    if stats["ambiguous_function_calls"]:
        incomplete_reasons.append(
            "calls to duplicate top-level function names were not resolved"
        )
    if stats["typed_nested_exception_handlers"]:
        incomplete_reasons.append(
            "some exceptions can escape nested typed handlers and were not expanded"
        )
    return {
        "schema_version": 1,
        "report_type": "acg-python-source-flow",
        "git_head": head,
        "scan_state": "dirty_worktree" if dirty else "clean_worktree",
        "files": stats["files"],
        "findings": ordered,
        "finding_count": len(ordered),
        "analysis_steps": budget[0],
        "stats": stats,
        "analysis_status": "incomplete" if incomplete_reasons else "within_limits",
        "analysis_incomplete_reasons": incomplete_reasons,
        "limits": {
            "tracked_python_files": MAX_SOURCE_FILES,
            "source_file_bytes": MAX_SOURCE_FILE_BYTES,
            "total_source_bytes": MAX_TOTAL_SOURCE_BYTES,
            "call_depth": MAX_CALL_DEPTH,
            "max_trace_steps": MAX_TRACE_STEPS,
            "max_findings": MAX_FINDINGS,
        },
    }


def ensure_flow_output_safe(
    repo: Path, output: Path, *, rules_path: Path | None = None
) -> FlowOutputTarget:
    """Validate and pin an output destination before the scan starts."""
    try:
        root, _, _, tracked_paths = _repo_metadata(repo)
    except SourceScanError as exc:
        raise SourceFlowError(str(exc)) from exc
    target = _open_flow_output_target(output)
    try:
        destination = target.path.resolve(strict=False)
        try:
            relative = destination.relative_to(root).as_posix()
        except ValueError:
            relative = None
        if relative is not None and relative in set(tracked_paths):
            raise SourceFlowError(
                "output path must not replace a tracked Python source file"
            )
        if rules_path is not None:
            try:
                if destination == rules_path.expanduser().absolute().resolve(strict=False):
                    raise SourceFlowError("output path must not replace the rules file")
            except OSError as exc:
                raise SourceFlowError(f"cannot resolve rules path: {exc}") from exc
        return target
    except Exception:
        target.close()
        raise


def _open_flow_output_target(path: Path) -> FlowOutputTarget:
    """Open every resolved parent component without following symlinks."""
    destination = path.expanduser().absolute()
    name = destination.name
    if name in {"", ".", ".."}:
        raise SourceFlowError("output path must name a file")
    try:
        parent = destination.parent.resolve(strict=True)
    except OSError as exc:
        raise SourceFlowError(f"cannot resolve output directory: {exc}") from exc
    if not parent.is_dir():
        raise SourceFlowError(f"output directory does not exist: {parent}")

    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0) | getattr(os, "O_NOFOLLOW", 0)
    parent_fd = -1
    try:
        parent_fd = os.open(parent.anchor, flags)
        for component in parent.parts[1:]:
            next_fd = os.open(component, flags, dir_fd=parent_fd)
            os.close(parent_fd)
            parent_fd = next_fd
        current = os.stat(parent, follow_symlinks=True)
        pinned = os.fstat(parent_fd)
        if (current.st_dev, current.st_ino) != (pinned.st_dev, pinned.st_ino):
            raise SourceFlowError("output directory changed during validation")
        try:
            os.stat(name, dir_fd=parent_fd, follow_symlinks=False)
        except FileNotFoundError:
            pass
        else:
            raise SourceFlowError("output path already exists; select a new path")
        return FlowOutputTarget(parent_fd, name, parent / name)
    except SourceFlowError:
        if parent_fd >= 0:
            os.close(parent_fd)
        raise
    except OSError as exc:
        if parent_fd >= 0:
            os.close(parent_fd)
        raise SourceFlowError(f"cannot inspect output path: {exc}") from exc


def write_flow_report(
    path: Path | FlowOutputTarget, report: dict[str, Any]
) -> None:
    """Write a report atomically without replacing an existing path."""
    payload = (
        json.dumps(report, sort_keys=True, indent=2, ensure_ascii=False) + "\n"
    ).encode("utf-8")
    if len(payload) > MAX_FLOW_REPORT_BYTES:
        raise SourceFlowError(f"flow report exceeds {MAX_FLOW_REPORT_BYTES} bytes")
    owns_target = not isinstance(path, FlowOutputTarget)
    target = _open_flow_output_target(path) if owns_target else path
    temporary: str | None = None
    try:
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
        for _ in range(10):
            temporary = f".{target.name}.{secrets.token_hex(8)}.tmp"
            try:
                fd = os.open(temporary, flags, 0o600, dir_fd=target.parent_fd)
                break
            except FileExistsError:
                temporary = None
        else:
            raise SourceFlowError("cannot create a unique temporary report file")
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.link(
            temporary,
            target.name,
            src_dir_fd=target.parent_fd,
            dst_dir_fd=target.parent_fd,
            follow_symlinks=False,
        )
        os.fsync(target.parent_fd)
    except OSError as exc:
        if isinstance(exc, FileExistsError):
            raise SourceFlowError(
                "output path already exists; select a new path"
            ) from exc
        raise SourceFlowError(f"cannot write flow report: {exc}") from exc
    finally:
        if temporary is not None:
            try:
                os.unlink(temporary, dir_fd=target.parent_fd)
            except OSError:
                pass
        if owns_target:
            target.close()
