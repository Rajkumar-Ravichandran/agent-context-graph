# Python source graph scan

`acg scan-python` creates a deterministic JSONL graph from tracked Python files in a Git worktree.
The scan is optional. It does not change the repository, database, or source files. It does not
import or execute Python code. It makes no model or network calls.

## Run the scan

```sh
acg scan-python --repo . --namespace source --out /tmp/acg-source.jsonl
acg validate --namespace source --strict-edges /tmp/acg-source.jsonl
acg init ./acg-demo.db
acg ingest --db ./acg-demo.db --namespace source --strict-edges /tmp/acg-source.jsonl
```

The output is written to a temporary file in the destination directory, then replaced atomically.
The command refuses to replace a tracked Python source file. A scan error leaves an existing output
file unchanged.

## Records and links

The scanner emits `entity` nodes for modules, classes, and functions. Each node has a `symbol_kind`,
qualified name, repository-relative path, start and end lines, content SHA-256, Git `HEAD`, and scan
state. It emits these edge types:

| Edge | Meaning |
| --- | --- |
| `DEFINES` | A module or enclosing symbol defines a class or function |
| `IMPORTS` | A tracked module imports another tracked module or symbol |
| `CALLS` | A statically resolved call targets a unique tracked symbol |

Every edge has an `evidence_class` in `props`. `EXTRACTED` means the declaration or import is
present in Python syntax. `INFERRED` means the scanner mapped a call site to a unique symbol using
its static resolution rules. A call expression is observed in source, but its target is a static
inference. This label does not prove that the call succeeds at runtime. It is provenance, not a
confidence score.

All nodes appear before edges. The output passes ACG strict edge validation.

## Resolution limits

- The scan uses files in the Git index. It includes staged and unstaged changes to those files. It
  does not include untracked Python files.
- The recorded Git commit is `HEAD`. When a tracked Python file is staged or modified, the node
  state is `dirty_worktree`. The content hash identifies the bytes that the scan read. The commit
  does not claim that dirty content exists in `HEAD`.
- Module names come from repository-relative paths. A leading `src/` directory is removed to map
  files to their importable package names. Local import edges resolve only when the path maps to a
  tracked module under that naming rule.
- Import edges cover module-level import statements. Function-local imports affect call-shadow
  checks but do not create import edges. Unresolved module-level imports are counted in the command
  summary and omitted from the graph.
- Absolute imports from nested packages resolve from the repository module root. Relative imports
  resolve from the importing module's package and are rejected when they move above the top level.
- Calls resolve only for direct names, imported symbols, imported module attributes, class-qualified
  methods, and recognized method receivers when the target is unique. Dynamic dispatch, reflection,
  arbitrary instance types, names shadowed by parameters or local assignments, and ambiguous names
  are not inferred. The reported call edges are not a complete Python call graph.
- The scanner rejects invalid UTF-8, syntax errors, symlinked paths, non-regular files, and files
  larger than 1,000,000 bytes. It scans at most 10,000 tracked Python files and 64,000,000 total
  source bytes.
- The graph stores names and source metadata. It does not store source text or prove that an import
  or call succeeds at runtime.
