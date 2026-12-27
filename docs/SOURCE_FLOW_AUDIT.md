# Python source-flow audit

`acg audit-python-flows` checks tracked Python source for flows from configured calls to
configured sink arguments. It reads source as text. It does not import or execute project code,
call a model, or use the network.

## Run the audit

```sh
acg audit-python-flows \
  --repo . \
  --rules examples/source-flow/rules.json \
  --out /tmp/acg-source-flows.json
```

The command writes a deterministic JSON report. A finding gives source and sink rule IDs, exact
file paths and lines, sink argument index, and the assignments and local calls on one path. The
report does not include source text. It includes the scanned `HEAD` and whether tracked Python
files have worktree changes. It refuses to replace any existing path, the rules file, or a tracked
Python source file. Select a new output path for each run. Exit code `3` means that a result was
written but the analyzer skipped a recursive call, reached its call
depth limit, encountered ambiguous duplicate function names, could not map tainted expanded
arguments to exact positions, or could not expand exceptions that escape nested typed handlers.
Review the report and rerun with narrower source if needed.

## Rule format

Rules use exact Python call syntax. A source call taints its return value. A sink rule checks the
listed zero-based positional arguments.

```json
{
  "schema_version": 1,
  "sources": [{"id": "stdin", "call": "input"}],
  "sinks": [{"id": "shell", "call": "os.system", "arguments": [0]}]
}
```

The complete example is in [`examples/source-flow/rules.json`](../examples/source-flow/rules.json).
Use call names that match the source syntax. The scanner does not resolve import aliases, package
attributes, or dynamically selected call targets. `arguments` checks zero-based positional
arguments. `keywords` checks named arguments. A sink rule needs one or both fields.

## Supported flow behavior

- Track names through assignments, augmented assignments, branches, loops, `with`, `try`, and
  returned values.
- Track values through expression composition and method receivers.
- Inspect function and class-method bodies. Follow direct calls to unique top-level functions in
  the same Python file. Bind positional, named, `*args`, and `**kwargs` values, then propagate
  tainted return values to the caller.
- Join branch states. If every branch replaces a tainted value with a constant, the old taint does
  not continue after the branch.
- Propagate taint through unknown calls. This can report a value after a sanitizer because the
  scanner does not prove sanitizer behavior.
- Mark findings from starred or mapping arguments as uncertain when it cannot map the value to an
  exact argument position. Mark the report as incomplete when this affects analysis.
- Use stable finding IDs and deterministic report ordering. Repeated paths to the same sink can
  produce separate findings when their evidence differs.

## Limits and correct use

This is a conservative source-review signal. A finding does not prove exploitability. A missing
finding does not prove safety. Review each result in source code.

The first version does not follow values across files or resolve class-method dispatch. It does not
model global state, object fields, container mutation, reflection, decorators, or implicit control
dependence. It does not treat function parameters as sources unless a configured source call creates
the taint. Call rules match exact syntax. Recursion is bounded. The report states when recursion,
call-depth, duplicate-name, expanded-argument, or nested exception-handler limits affect analysis.
The scan has limits for tracked file count, file size, total source bytes, analysis steps, trace
length, finding count, and output size.

Keep rules narrow and review false positives. Add a regression fixture for every new source or sink
rule that enters a project policy.
