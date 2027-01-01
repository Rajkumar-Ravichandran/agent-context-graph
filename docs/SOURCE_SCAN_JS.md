# JavaScript and TypeScript source graph

`acg scan-js` creates a deterministic JSONL graph from tracked JavaScript, JSX, TypeScript, and
TSX files. The parser is optional. Install it with:

```sh
pip install -e ".[source-js]"
```

The command does not import or execute source. It makes no model or network calls. It reads source
files and records their paths, line ranges, SHA-256 hashes, Git `HEAD`, language, and scan state.
It does not store source text.

## Run the scan

```sh
acg scan-js --repo . --namespace source --out /tmp/acg-source-js.jsonl
acg validate --namespace source --strict-edges /tmp/acg-source-js.jsonl
```

The output is written to a temporary file in the destination directory, then replaced atomically.
The command refuses to replace a tracked JavaScript or TypeScript source file. A scan error leaves
an existing output file unchanged.

## Graph records

The scanner emits one `entity` node for each tracked source module. It emits an `IMPORTS` edge for a
literal relative ES import or re-export when it resolves to exactly one tracked module. The edge
records the source location and the original import string. Package imports and unresolved relative
imports do not create edges. The summary reports unresolved relative imports and the subset that
have more than one matching tracked module.

Extensionless imports resolve only when one supported file or `index` file matches. Imports that
end in `.js`, `.mjs`, or `.cjs` can map to the corresponding TypeScript source suffix when that
source file is tracked and the runtime suffix is absent. Ambiguous matches are omitted and counted
as unresolved.

## Limits

- The scan uses files in the Git index. It includes staged and unstaged changes to tracked files.
  It does not include untracked files.
- The scanner follows relative ES `import` and `export ... from` statements with literal paths. It
  does not resolve path aliases, package exports, CommonJS `require`, dynamic imports, computed
  paths, or runtime module loaders.
- The scanner creates module-level relationships. It does not infer function calls or prove that a
  module loads at runtime.
- Syntax errors or unsupported syntax mark that module as `parse_status: incomplete` and omit its
  import edges. The graph summary lists the affected paths and reports `analysis_status: incomplete`.
  The CLI writes this partial graph and returns exit code `3`; inspect the paths and run the full
  test suite.
- The scanner rejects invalid UTF-8, symlinked paths, non-regular files, and files larger than
  1,000,000 bytes. It scans at most 10,000 tracked files and 64,000,000 total source bytes.
- Tree-sitter grammars are optional binary packages. Install them before using `scan-js` or before
  asking `test-impact` to trace JavaScript or TypeScript changes.
