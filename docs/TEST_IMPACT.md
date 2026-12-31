# Test impact report

`acg test-impact` lists tests that may cover changed Python code. It reads the current Git worktree
and compares it with a commit or ref. It does not run tests, import source, or call a model.

```sh
acg test-impact --repo . --base origin/main
```

The JSON report includes the compared commits, changed files, candidate test paths, and the reason
for each candidate. Graph-based candidates include a `dependency_paths` entry from a test symbol
to a changed source symbol, with each static relationship shown. Filename matches have no graph
path. Reasons come from statically resolved `CALLS` and `IMPORTS` edges in `acg scan-python`, plus
exact `test_<module>.py` or `<module>_test.py` filename matches.

A changed file seeds all symbols in that file. A dependency path does not identify the changed
line or prove that the named symbol changed in the diff.

The report always recommends the full suite when there are changes. It highlights additional
reasons when a change cannot be mapped, such as a non-Python file, an untracked Python file, a
deleted or unscanned module, or no candidate test. Use candidates to prioritize a fast local run.
Run the full suite before you merge. Dynamic dispatch, generated code, non-Python runtime links,
and custom test discovery can be absent from the static graph.

The command includes staged, unstaged, and untracked files. Git paths are read as data; the command
does not execute repository code or write files.
