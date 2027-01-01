from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import pytest

from acg.cli import main
from acg.source_scan import SourceScanError
from acg.source_scan_js import scan_javascript_sources
from acg.validate import validate_jsonl_file


def _repo(path: Path, files: dict[str, str]) -> Path:
    path.mkdir(parents=True)
    subprocess.run(["git", "init", "-q"], cwd=path, check=True)
    for relative, content in files.items():
        target = path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    subprocess.run(["git", "add", "--all"], cwd=path, check=True)
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "commit",
            "-qm",
            "base",
        ],
        cwd=path,
        check=True,
    )
    return path


def _encode(rows: list[dict[str, object]]) -> str:
    return "".join(
        json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n" for row in rows
    )


def test_scan_is_deterministic_and_resolves_ts_jsx_imports(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "src/app.tsx": "import { Button } from './button.js';\nexport { theme } from './styles/index.js';\nexport const App = () => <Button />;\n",
            "src/button.tsx": "export function Button() { return <button />; }\n",
            "src/styles/index.ts": "export const theme = {};\n",
            "src/unrelated.js": "export const value = 1;\n",
        },
    )

    first, summary = scan_javascript_sources(repo, namespace="source")
    second, second_summary = scan_javascript_sources(repo, namespace="source")

    assert _encode(first) == _encode(second)
    assert summary == second_summary
    assert summary["files"] == 4
    assert summary["edges"] == 2
    assert summary["unresolved_imports"] == 0
    labels = {row["id"]: row["label"] for row in first if row["record_type"] == "node"}
    assert labels["code:module:src/app.tsx"] == "module src/app.tsx"
    imports = [row for row in first if row["record_type"] == "edge"]
    assert {labels[row["dst_id"]] for row in imports} == {
        "module src/button.tsx",
        "module src/styles/index.ts",
    }
    assert all(row["props"]["evidence_class"] == "EXTRACTED" for row in imports)
    app = next(row for row in first if row.get("id") == "code:module:src/app.tsx")
    assert (
        app["props"]["content_sha256"]
        == hashlib.sha256((repo / "src/app.tsx").read_bytes()).hexdigest()
    )

    output = tmp_path / "graph.jsonl"
    output.write_text(_encode(first), encoding="utf-8")
    counts = validate_jsonl_file(output, namespace="source", strict_edges=True)
    assert counts == {"nodes": summary["nodes"], "edges": summary["edges"]}


def test_scan_reports_unresolved_relative_imports_and_ignores_package_imports(
    tmp_path: Path,
) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "src/app.ts": "import React from 'react';\nimport './missing.js';\nimport './valid.js';\n"
        },
    )
    (repo / "src/valid.ts").write_text("export const valid = true;\n", encoding="utf-8")
    subprocess.run(["git", "add", "src/valid.ts"], cwd=repo, check=True)

    rows, summary = scan_javascript_sources(repo, namespace="n")

    assert summary["files"] == 2
    assert summary["edges"] == 1
    assert summary["unresolved_imports"] == 1
    assert (
        next(row for row in rows if row["record_type"] == "edge")["props"][
            "import_name"
        ]
        == "./valid.js"
    )


def test_scan_marks_parser_failures_and_keeps_other_module_nodes(
    tmp_path: Path,
) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "src/bad.tsx": (
                "import { safe } from './safe.js';\n"
                "import { broken from './safe.js';\n"
                "export const label = <p>Data & Security</p>;\n"
            ),
            "src/safe.ts": "export const safe = true;\n",
            "src/good.ts": "export const ready = true;\n",
        },
    )

    rows, summary = scan_javascript_sources(repo, namespace="n")

    assert summary["analysis_status"] == "incomplete"
    assert summary["parse_errors"] == 1
    assert summary["parse_error_paths"] == ["src/bad.tsx"]
    assert summary["nodes"] == 3
    assert summary["edges"] == 1
    edge = next(row for row in rows if row["record_type"] == "edge")
    assert edge["src_id"] == "code:module:src/bad.tsx"
    assert edge["dst_id"] == "code:module:src/safe.ts"
    bad = next(row for row in rows if row.get("id") == "code:module:src/bad.tsx")
    assert bad["props"]["parse_status"] == "incomplete"
    good = next(row for row in rows if row.get("id") == "code:module:src/good.ts")
    assert good["props"]["parse_status"] == "complete"


def test_scan_reports_ambiguous_extensionless_imports(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "src/app.ts": "import './choice';\n",
            "src/choice.ts": "export const choice = 'ts';\n",
            "src/choice.tsx": "export const choice = 'tsx';\n",
        },
    )

    _, summary = scan_javascript_sources(repo, namespace="n")

    assert summary["edges"] == 0
    assert summary["unresolved_imports"] == 1
    assert summary["ambiguous_imports"] == 1


def test_scan_resolves_jsonc_tsconfig_path_aliases_from_config_directory(
    tmp_path: Path,
) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "frontend/tsconfig.json": (
                "\ufeff{\n"
                "  // Next.js aliases use the frontend directory as the root.\n"
                '  "compilerOptions": {\n'
                '    "baseUrl": ".",\n'
                '    "paths": { "@/*": ["./*", "./fallback/*"], "@/exact": ["./lib/value.ts"] },\n'
                "  },\n"
                "}\n"
            ),
            "frontend/app/page.tsx": (
                'import { Card } from "@/components/Card";\n'
                'import { value } from "@/lib/value.js";\n'
                'import { backup } from "@/backup";\n'
                'import { exact } from "@/exact";\n'
                "export const Page = () => <Card value={value} />;\n"
            ),
            "frontend/components/Card.tsx": "export const Card = () => null;\n",
            "frontend/lib/value.ts": "export const value = 1;\n",
            "frontend/fallback/backup.ts": "export const backup = true;\n",
            "frontend/fallback/exact.ts": "export const exact = 'wildcard';\n",
            "outside/components/Card.tsx": "export const Card = () => null;\n",
        },
    )

    rows, summary = scan_javascript_sources(repo, namespace="n")

    assert summary["analysis_status"] == "complete"
    assert summary["tsconfig_paths"] == 1
    assert summary["tsconfig_errors"] == []
    assert summary["alias_imports"] == 4
    assert summary["unresolved_aliases"] == 0
    assert summary["edges"] == 4
    edges = [row for row in rows if row["record_type"] == "edge"]
    assert {row["props"]["import_name"] for row in edges} == {
        "@/components/Card",
        "@/lib/value.js",
        "@/backup",
        "@/exact",
    }
    assert {row["props"]["resolution"] for row in edges} == {"tsconfig_paths"}
    exact = next(row for row in edges if row["props"]["import_name"] == "@/exact")
    assert exact["dst_id"] == "code:module:frontend/lib/value.ts"


def test_scan_reports_unresolved_alias_and_incomplete_config(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "tsconfig.json": '{"compilerOptions":{"paths":{"@/*":["src/*"]}}}\n',
            "src/page.ts": 'import "@/missing";\n',
        },
    )

    _, summary = scan_javascript_sources(repo, namespace="n")

    assert summary["analysis_status"] == "complete"
    assert summary["alias_imports"] == 1
    assert summary["unresolved_aliases"] == 1
    assert summary["unresolved_imports"] == 1
    assert summary["unresolved_import_details"] == [
        {
            "path": "src/page.ts",
            "line": 1,
            "column": 0,
            "specifier": "@/missing",
            "resolution": "tsconfig_paths",
            "ambiguous": False,
        }
    ]


def test_scan_separates_known_assets_and_generated_imports_from_unresolved_sources(
    tmp_path: Path,
) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "src/page.ts": (
                'import data from "./data.json";\n'
                'import "./styles.css";\n'
                'import "./.next/types/routes.d.ts";\n'
            ),
            "src/data.json": '{"ready":true}\n',
            "src/styles.css": "body { color: black; }\n",
        },
    )

    _, summary = scan_javascript_sources(repo, namespace="n")

    assert summary["edges"] == 0
    assert summary["unresolved_imports"] == 0
    assert summary["ignored_non_source_imports"] == 3


def test_scan_marks_unfollowed_tsconfig_extends_as_incomplete(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "tsconfig.json": '{"extends":"@company/tsconfig/base"}\n',
            "src/page.ts": 'import "@/component";\n',
        },
    )

    _, summary = scan_javascript_sources(repo, namespace="n")

    assert summary["analysis_status"] == "incomplete"
    assert summary["tsconfig_errors"] == [
        "tsconfig.json: inherited tsconfig options are not followed"
    ]


def test_scan_resolves_repo_local_inherited_tsconfig_aliases(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "config/tsconfig.base.json": (
                '{"compilerOptions":{"baseUrl":"../shared","paths":{"@/*":["./*"]}}}\n'
            ),
            "frontend/tsconfig.json": '{"extends":"../config/tsconfig.base.json"}\n',
            "frontend/page.ts": 'import "@/component";\n',
            "shared/component.ts": "export const component = true;\n",
        },
    )

    rows, summary = scan_javascript_sources(repo, namespace="n")

    assert summary["analysis_status"] == "complete"
    assert summary["tsconfig_errors"] == []
    assert summary["alias_imports"] == 1
    edge = next(row for row in rows if row["record_type"] == "edge")
    assert edge["src_id"] == "code:module:frontend/page.ts"
    assert edge["dst_id"] == "code:module:shared/component.ts"


def test_scan_child_tsconfig_overrides_inherited_path_aliases(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "tsconfig.base.json": (
                '{"compilerOptions":{"baseUrl":"./shared","paths":{"@/*":["./*"]}}}\n'
            ),
            "frontend/tsconfig.json": (
                '{"extends":"../tsconfig.base.json","compilerOptions":'
                '{"baseUrl":"./lib","paths":{"~/*":["./*"]}}}\n'
            ),
            "frontend/page.ts": 'import "~/component";\nimport "@/component";\n',
            "frontend/lib/component.ts": "export const component = true;\n",
            "shared/component.ts": "export const component = true;\n",
        },
    )

    rows, summary = scan_javascript_sources(repo, namespace="n")

    assert summary["analysis_status"] == "complete"
    assert summary["tsconfig_errors"] == []
    assert summary["alias_imports"] == 1
    assert summary["unresolved_aliases"] == 0
    edges = [row for row in rows if row["record_type"] == "edge"]
    assert len(edges) == 1
    assert edges[0]["dst_id"] == "code:module:frontend/lib/component.ts"


def test_scan_multiple_tsconfig_extends_uses_later_paths_and_inherited_base_url(
    tmp_path: Path,
) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "first/base.json": (
                '{"compilerOptions":{"baseUrl":"./root-a",'
                '"paths":{"@first/*":["./src/*"]}}}\n'
            ),
            "second/base.json": '{"compilerOptions":{"paths":{"@second/*":["./src/*"]}}}\n',
            "app/tsconfig.json": (
                '{"extends":["../first/base.json","../second/base.json"]}\n'
            ),
            "app/page.ts": 'import "@second/component";\nimport "@first/component";\n',
            "first/root-a/src/component.ts": "export const component = true;\n",
            "first/src/component.ts": "export const component = false;\n",
        },
    )

    rows, summary = scan_javascript_sources(repo, namespace="n")

    assert summary["analysis_status"] == "complete"
    assert summary["tsconfig_errors"] == []
    assert summary["alias_imports"] == 1
    edges = [row for row in rows if row["record_type"] == "edge"]
    assert len(edges) == 1
    assert edges[0]["dst_id"] == "code:module:first/root-a/src/component.ts"


def test_scan_marks_local_tsconfig_extends_cycle_as_incomplete(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "tsconfig.json": '{"extends":"./config.json"}\n',
            "config.json": '{"extends":"./tsconfig.json"}\n',
            "src/page.ts": 'import "@/component";\n',
            "src/component.ts": "export const component = true;\n",
        },
    )

    _, summary = scan_javascript_sources(repo, namespace="n")

    assert summary["analysis_status"] == "incomplete"
    assert summary["tsconfig_errors"] == [
        "tsconfig.json: tsconfig extends cycle detected"
    ]


def test_invalid_nested_tsconfig_does_not_fall_back_to_parent_aliases(
    tmp_path: Path,
) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "tsconfig.json": ('{"compilerOptions":{"paths":{"@/*":["shared/*"]}}}\n'),
            "frontend/tsconfig.json": '{"extends":"./base.json"}\n',
            "frontend/page.ts": 'import "@/component";\n',
            "shared/component.ts": "export const component = true;\n",
        },
    )

    rows, summary = scan_javascript_sources(repo, namespace="n")

    assert summary["analysis_status"] == "incomplete"
    assert summary["edges"] == 0
    assert summary["unresolved_imports"] == 0
    assert not any(row.get("src_id") == "code:module:frontend/page.ts" for row in rows)


def test_scan_rejects_symlinked_tracked_source(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "repo", {"src/app.ts": "export const app = true;\n"})
    (repo / "src/app.ts").unlink()
    (repo / "src/app.ts").symlink_to(tmp_path / "outside.ts")
    (tmp_path / "outside.ts").write_text(
        "export const secret = true;\n", encoding="utf-8"
    )

    with pytest.raises(SourceScanError, match="cannot safely read"):
        scan_javascript_sources(repo, namespace="n")


def test_scan_js_cli_writes_validated_jsonl(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "src/app.js": "import { core } from './core.js';\nvoid core;\n",
            "src/core.js": "export const core = 1;\n",
        },
    )
    output = tmp_path / "graph.jsonl"

    assert (
        main(["scan-js", "--repo", str(repo), "--namespace", "n", "--out", str(output)])
        == 0
    )

    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "ok"
    assert result["files"] == 2
    assert validate_jsonl_file(output, namespace="n", strict_edges=True) == {
        "nodes": 2,
        "edges": 1,
    }


def test_scan_js_cli_refuses_to_replace_tracked_python_source(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "src/app.ts": "export const app = true;\n",
            "src/main.py": "value = 1\n",
        },
    )
    original = (repo / "src/main.py").read_bytes()

    assert (
        main(
            [
                "scan-js",
                "--repo",
                str(repo),
                "--namespace",
                "n",
                "--out",
                str(repo / "src/main.py"),
            ]
        )
        == 2
    )

    assert (
        "must not replace a tracked Python or JavaScript/TypeScript source file"
        in capsys.readouterr().err
    )
    assert (repo / "src/main.py").read_bytes() == original


def test_scan_js_cli_writes_incomplete_graph_and_returns_three(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = _repo(
        tmp_path / "repo",
        {"src/page.tsx": "export const label = <p>Data & Security</p>;\n"},
    )
    output = tmp_path / "graph.jsonl"

    assert (
        main(["scan-js", "--repo", str(repo), "--namespace", "n", "--out", str(output)])
        == 3
    )

    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "incomplete"
    assert result["parse_error_paths"] == ["src/page.tsx"]
    assert validate_jsonl_file(output, namespace="n", strict_edges=True) == {
        "nodes": 1,
        "edges": 0,
    }
