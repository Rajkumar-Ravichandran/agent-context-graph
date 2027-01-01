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
literal ES import or re-export when it resolves to exactly one tracked module. The edge records the
source location, the original import string, and the resolution method. Package imports and
unresolved local imports do not create edges. The summary reports unresolved relative and alias
imports, ambiguous imports, and tracked asset or generated imports that the source graph ignores.

Extensionless imports resolve only when one supported file or `index` file matches. Imports that
end in `.js`, `.mjs`, or `.cjs` can map to the corresponding TypeScript source suffix when that
source file is tracked and the runtime suffix is absent. Ambiguous matches are omitted and counted
as unresolved.

A source file uses the nearest tracked `tsconfig.json` in its directory tree. The scanner reads
`compilerOptions.paths` and resolves targets relative to `baseUrl`, or to the config directory when
`baseUrl` is absent. It uses the most specific matching alias pattern and tries target paths in
their configured order. It supports JSON comments and trailing commas. It follows one or more
repo-local relative `extends` configs when each config is tracked. For an array, later configs
override earlier values. It preserves inherited `baseUrl` and `paths` values. Package-based,
outside-repository, untracked, cyclic, or invalid inheritance makes the scan incomplete and adds a
diagnostic. The graph can still contain valid edges from other files.

## Limits

- The scan uses files in the Git index. It includes staged and unstaged changes to tracked files.
  It does not include untracked files.
- The scanner follows literal ES `import` and `export ... from` statements. It resolves relative
  paths and supported local `tsconfig` aliases. It does not resolve package exports, CommonJS
  `require`, dynamic imports, computed paths, or runtime module loaders.
- The scanner creates module-level relationships. It does not infer function calls or prove that a
  module loads at runtime.
- Syntax errors or unsupported syntax mark that module as `parse_status: incomplete`. The scanner
  can keep literal imports from import statements that the parser read without errors. It omits
  malformed import statements. The graph summary lists affected paths and reports
  `analysis_status: incomplete`. The CLI writes this partial graph and returns exit code `3`;
  inspect the paths and run the full test suite.
- The scanner rejects invalid UTF-8, symlinked paths, non-regular files, and files larger than
  1,000,000 bytes. It scans at most 10,000 tracked files and 64,000,000 total source bytes.
- Tree-sitter grammars are optional binary packages. Install them before using `scan-js` or before
  asking `test-impact` to trace JavaScript or TypeScript changes.
