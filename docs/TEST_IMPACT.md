# Test impact report

`acg test-impact` lists tests that may cover changed Python, JavaScript, and TypeScript code. It reads the current Git worktree
and compares it with a commit or ref. It does not run tests, import source, or call a model.

```sh
acg test-impact --repo . --base origin/main
```

The JSON report includes the compared commits, changed files, candidate test paths, and the reason
for each candidate. Graph-based candidates include a `dependency_paths` entry from a test symbol
to a changed source symbol, with each static relationship shown. Filename matches have no graph
path. Python reasons come from statically resolved `CALLS` and `IMPORTS` edges in `acg scan-python`.
JavaScript and TypeScript reasons come from literal ES imports and re-exports, including supported
local `tsconfig` path aliases, when the optional `source-js` extra is installed. Filename matches
also apply: `test_<module>.py`,
`<module>_test.py`, and `*.test.*` or `*.spec.*` files.

A changed file seeds all symbols in that file. A dependency path does not identify the changed
line or prove that the named symbol changed in the diff.

The report always recommends the full suite when there are changes. It highlights additional
reasons when a change cannot be mapped, such as a non-source file, an untracked source file, a
deleted or unscanned module, or no candidate test. If the optional parser is missing, JavaScript
and TypeScript changes receive a full-suite reason. Use candidates to prioritize a fast local run.
The report also names source files that the optional parser could not parse. It may include import
links from the other files, but those links are incomplete.
Run the full suite before you merge. Dynamic dispatch, generated code, CommonJS calls, package
exports, inherited `tsconfig` options, non-source runtime links, and custom test discovery can be
absent from the graph. A `tsconfig` that needs unsupported inheritance makes the JavaScript and
TypeScript scan incomplete and adds a full-suite reason.

The command includes staged, unstaged, and untracked files. Git paths are read as data; the command
does not execute repository code or write files.
