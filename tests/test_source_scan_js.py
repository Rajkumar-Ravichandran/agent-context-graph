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
            "src/bad.tsx": "export const label = <p>Data & Security</p>;\n",
            "src/good.ts": "export const ready = true;\n",
        },
    )

    rows, summary = scan_javascript_sources(repo, namespace="n")

    assert summary["analysis_status"] == "incomplete"
    assert summary["parse_errors"] == 1
    assert summary["parse_error_paths"] == ["src/bad.tsx"]
    assert summary["nodes"] == 2
    assert summary["edges"] == 0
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
