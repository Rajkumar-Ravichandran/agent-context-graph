from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import pytest

from acg.cli import main
from acg.source_scan import SourceScanError, scan_python_sources
from acg.validate import validate_jsonl_file


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


def _repo(path: Path, files: dict[str, bytes | str]) -> Path:
    path.mkdir(parents=True)
    _git(path, "init", "-q")
    for relative, content in files.items():
        target = path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content.encode("utf-8") if isinstance(content, str) else content)
    _git(path, "add", "--all")
    subprocess.run(
        ["git", "-c", "user.name=Test Fixture", "-c", "user.email=test@example.invalid", "commit", "-qm", "fixture"],
        cwd=path,
        check=True,
        capture_output=True,
    )
    return path


def _rows_by_label(rows: list[dict]) -> dict[str, dict]:
    return {row["label"]: row for row in rows if row["record_type"] == "node"}


def test_scan_is_deterministic_and_emits_strictly_valid_graph(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "repo", {
        "pkg/__init__.py": "from .util import lookup as package_lookup\n",
        "pkg/util.py": "def lookup(value):\n    return value\n\nclass Service:\n    def run(self):\n        return lookup(1)\n\n    def again(self):\n        return self.run()\n",
        "pkg/app.py": (
            "from .util import lookup as find, Service\n"
            "import pkg.util as util\nimport pkg.util\n\n"
            "def entry():\n"
            "    return find(util.lookup(1)), pkg.util.lookup(2), Service().run()\n"
        ),
    })
    first, summary = scan_python_sources(repo, namespace="source")
    second, second_summary = scan_python_sources(repo, namespace="source")

    encode = lambda rows: "".join(json.dumps(row, sort_keys=True, separators=(",", ":")) + "\n" for row in rows)
    assert encode(first) == encode(second)
    assert summary == second_summary
    assert summary["files"] == 3
    assert summary["scan_state"] == "clean_worktree"
    assert all(row["namespace"] == "source" for row in first)

    labels = _rows_by_label(first)
    service = labels["class pkg.util.Service"]
    assert service["props"]["path"] == "pkg/util.py"
    assert service["props"]["line_start"] == 4
    assert service["props"]["line_end"] == 9
    assert service["props"]["content_sha256"] == hashlib.sha256((repo / "pkg/util.py").read_bytes()).hexdigest()
    assert service["props"]["git_head"] == subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=repo, text=True
    ).strip()
    assert {row["rel_type"] for row in first if row["record_type"] == "edge"} >= {
        "DEFINES", "IMPORTS", "CALLS"
    }
    edge_classes = {
        rel_type: {
            row["props"]["evidence_class"]
            for row in first
            if row["record_type"] == "edge" and row["rel_type"] == rel_type
        }
        for rel_type in ("DEFINES", "IMPORTS", "CALLS")
    }
    assert edge_classes == {
        "DEFINES": {"EXTRACTED"},
        "IMPORTS": {"EXTRACTED"},
        "CALLS": {"INFERRED"},
    }
    call_edges = [
        row for row in first if row["record_type"] == "edge" and row["rel_type"] == "CALLS"
    ]
    assert any(edge["dst_id"] == service["id"] for edge in call_edges)
    assert any(edge["props"].get("call_name") == "self.run" for edge in call_edges)
    assert any(edge["props"].get("call_name") == "pkg.util.lookup" for edge in call_edges)

    output = tmp_path / "graph.jsonl"
    output.write_text(encode(first), encoding="utf-8")
    counts = validate_jsonl_file(output, namespace="source", strict_edges=True)
    assert counts == {"nodes": summary["nodes"], "edges": summary["edges"]}


def test_scan_resolves_only_unambiguous_local_calls(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "repo", {
        "left.py": "def shared():\n    return 1\n\ndef caller():\n    return shared()\n",
        "right.py": "def shared():\n    return 2\n\ndef caller():\n    return shared()\n",
        "main.py": "from left import shared as left_shared\n\ndef run(dynamic):\n    left_shared()\n    dynamic()\n    getattr(dynamic, 'call')()\n",
    })
    rows, summary = scan_python_sources(repo, namespace="n")
    nodes = _rows_by_label(rows)
    edges = [row for row in rows if row["record_type"] == "edge"]
    calls = [edge for edge in edges if edge["rel_type"] == "CALLS"]

    assert any(edge["src_id"] == nodes["function main.run"]["id"] and edge["dst_id"] == nodes["function left.shared"]["id"] for edge in calls)
    assert any(edge["src_id"] == nodes["function left.caller"]["id"] and edge["dst_id"] == nodes["function left.shared"]["id"] for edge in calls)
    assert not any(edge["src_id"] == nodes["function right.caller"]["id"] and edge["dst_id"] == nodes["function left.shared"]["id"] for edge in calls)
    assert summary["unresolved_calls"] >= 2


def test_scan_keeps_redefinitions_distinct_and_does_not_guess_calls(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "repo", {
        "main.py": (
            "def helper():\n    return 1\n\n"
            "def helper():\n    return 2\n\n"
            "def caller():\n    return helper()\n"
        ),
    })
    rows, summary = scan_python_sources(repo, namespace="n")
    helpers = [
        row for row in rows
        if row["record_type"] == "node" and row["props"].get("qualified_name") == "helper"
    ]
    caller = next(
        row for row in rows
        if row["record_type"] == "node" and row["props"].get("qualified_name") == "caller"
    )
    calls = [row for row in rows if row["record_type"] == "edge" and row["rel_type"] == "CALLS"]
    assert len(helpers) == 2
    assert len({row["id"] for row in helpers}) == 2
    assert not any(row["src_id"] == caller["id"] for row in calls)
    assert summary["unresolved_calls"] == 1


def test_scan_omits_calls_with_local_or_parameter_shadowing(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "repo", {
        "main.py": (
            "def target():\n    return 1\n\n"
            "def argument_shadow(target):\n    return target()\n\n"
            "def assignment_shadow():\n    target = lambda: 2\n    return target()\n\n"
            "def import_shadow():\n    from helpers import helper as target\n    return target()\n\n"
            "def nested_call():\n"
            "    def helper():\n        return target()\n"
            "    return helper()\n"
        ),
    })
    rows, summary = scan_python_sources(repo, namespace="n")
    nodes = _rows_by_label(rows)
    calls = [row for row in rows if row["record_type"] == "edge" and row["rel_type"] == "CALLS"]
    target = nodes["function main.target"]
    helper = nodes["function main.nested_call.helper"]
    assert not any(edge["src_id"] == nodes["function main.argument_shadow"]["id"] for edge in calls)
    assert not any(edge["src_id"] == nodes["function main.assignment_shadow"]["id"] for edge in calls)
    assert not any(edge["src_id"] == nodes["function main.import_shadow"]["id"] for edge in calls)
    assert any(edge["src_id"] == helper["id"] and edge["dst_id"] == target["id"] for edge in calls)
    assert any(
        edge["src_id"] == nodes["function main.nested_call"]["id"]
        and edge["dst_id"] == helper["id"]
        for edge in calls
    )
    assert summary["unresolved_calls"] == 3


def test_scan_resolves_only_bound_method_receivers(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "repo", {
        "main.py": (
            "class Worker:\n"
            "    def action(self):\n        return 1\n\n"
            "    def instance_call(self):\n        return self.action()\n\n"
            "    def receiver_parameter(self, cls):\n        return cls.action()\n\n"
            "    def receiver_rebound(self):\n"
            "        self = object()\n        return self.action()\n\n"
            "    @staticmethod\n"
            "    def static_call(self):\n        return self.action()\n\n"
            "    @classmethod\n"
            "    def class_call(cls):\n        return cls.action()\n"
        ),
    })
    rows, _ = scan_python_sources(repo, namespace="n")
    nodes = _rows_by_label(rows)
    calls = [row for row in rows if row["record_type"] == "edge" and row["rel_type"] == "CALLS"]
    action = nodes["function main.Worker.action"]

    assert any(
        row["src_id"] == nodes["function main.Worker.instance_call"]["id"]
        and row["dst_id"] == action["id"]
        for row in calls
    )
    assert any(
        row["src_id"] == nodes["function main.Worker.class_call"]["id"]
        and row["dst_id"] == action["id"]
        for row in calls
    )
    for name in ("receiver_parameter", "receiver_rebound", "static_call"):
        assert not any(
            row["src_id"] == nodes[f"function main.Worker.{name}"]["id"]
            and row["dst_id"] == action["id"]
            for row in calls
        )


def test_scan_omits_calls_after_imported_module_attribute_rebinding(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "repo", {
        "pkg/__init__.py": "",
        "pkg/util.py": "def lookup():\n    return 1\n",
        "main.py": (
            "import pkg.util as util\n"
            "def rebound():\n"
            "    util.lookup = lambda: 2\n"
            "    return util.lookup()\n\n"
            "def unchanged():\n"
            "    return util.lookup()\n"
        ),
    })
    rows, _ = scan_python_sources(repo, namespace="n")
    nodes = _rows_by_label(rows)
    lookup = nodes["function pkg.util.lookup"]
    calls = [row for row in rows if row["record_type"] == "edge" and row["rel_type"] == "CALLS"]

    assert not any(
        row["src_id"] == nodes["function main.rebound"]["id"]
        and row["dst_id"] == lookup["id"]
        for row in calls
    )
    assert any(
        row["src_id"] == nodes["function main.unchanged"]["id"]
        and row["dst_id"] == lookup["id"]
        for row in calls
    )


def test_scan_does_not_resolve_relative_import_above_top_level(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "repo", {
        "outer.py": "def thing():\n    return 1\n",
        "pkg/__init__.py": "",
        "pkg/mod.py": "from ..outer import thing\n",
    })
    rows, summary = scan_python_sources(repo, namespace="n")
    imports = [row for row in rows if row["record_type"] == "edge" and row["rel_type"] == "IMPORTS"]
    assert imports == []
    assert summary["unresolved_imports"] == 1


def test_scan_resolves_absolute_import_from_nested_test_package(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "repo", {
        "app.py": "def run():\n    return 1\n",
        "tests/test_app.py": "from app import run\n\ndef test_run():\n    assert run() == 1\n",
    })

    rows, summary = scan_python_sources(repo, namespace="n")

    nodes = _rows_by_label(rows)
    imports = [row for row in rows if row["record_type"] == "edge" and row["rel_type"] == "IMPORTS"]
    calls = [row for row in rows if row["record_type"] == "edge" and row["rel_type"] == "CALLS"]
    assert summary["unresolved_imports"] == 0
    assert any(
        row["src_id"] == nodes["module tests.test_app"]["id"]
        and row["dst_id"] == nodes["function app.run"]["id"]
        for row in imports
    )
    assert any(
        row["src_id"] == nodes["function tests.test_app.test_run"]["id"]
        and row["dst_id"] == nodes["function app.run"]["id"]
        for row in calls
    )


def test_scan_maps_src_layout_to_importable_package_names(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "repo", {
        "src/acme/__init__.py": "",
        "src/acme/service.py": "def run():\n    return 1\n",
        "tests/test_service.py": (
            "from acme.service import run\n\n"
            "def test_run():\n    assert run() == 1\n"
        ),
    })

    rows, summary = scan_python_sources(repo, namespace="n")

    nodes = _rows_by_label(rows)
    imports = [row for row in rows if row["record_type"] == "edge" and row["rel_type"] == "IMPORTS"]
    calls = [row for row in rows if row["record_type"] == "edge" and row["rel_type"] == "CALLS"]
    assert summary["unresolved_imports"] == 0
    assert "module acme.service" in nodes
    assert any(
        row["src_id"] == nodes["module tests.test_service"]["id"]
        and row["dst_id"] == nodes["function acme.service.run"]["id"]
        for row in imports
    )
    assert any(
        row["src_id"] == nodes["function tests.test_service.test_run"]["id"]
        and row["dst_id"] == nodes["function acme.service.run"]["id"]
        for row in calls
    )


def test_scan_does_not_execute_source_and_marks_dirty_worktree(tmp_path: Path) -> None:
    marker = tmp_path / "executed.txt"
    repo = _repo(tmp_path / "repo", {
        "danger.py": f"from pathlib import Path\nPath({str(marker)!r}).write_text('ran')\n",
    })
    rows, summary = scan_python_sources(repo, namespace="n")
    assert not marker.exists()
    assert summary["scan_state"] == "clean_worktree"

    source = repo / "danger.py"
    source.write_text("def changed():\n    return 4\n", encoding="utf-8")
    rows, summary = scan_python_sources(repo, namespace="n")
    assert summary["scan_state"] == "dirty_worktree"
    module = next(row for row in rows if row.get("props", {}).get("symbol_kind") == "module")
    assert module["props"]["content_sha256"] == hashlib.sha256(source.read_bytes()).hexdigest()


@pytest.mark.parametrize(
    ("filename", "content", "expected"),
    [
        ("bad.py", b"def broken(:\n", "cannot parse bad.py"),
        ("bad.py", b"\xff\xfe", "invalid UTF-8 in bad.py"),
    ],
)
def test_scan_reports_invalid_python_source(tmp_path: Path, filename: str, content: bytes, expected: str) -> None:
    repo = _repo(tmp_path / "repo", {filename: content})
    with pytest.raises(SourceScanError, match=expected):
        scan_python_sources(repo, namespace="n")


def test_scan_rejects_tracked_symlinks_and_symlinked_parents(tmp_path: Path) -> None:
    outside = tmp_path / "outside.py"
    outside.write_text("def secret():\n    return 1\n", encoding="utf-8")
    repo = _repo(tmp_path / "repo", {"safe.py": "def safe():\n    return 1\n"})
    (repo / "linked.py").symlink_to(outside)
    _git(repo, "add", "linked.py")
    with pytest.raises(SourceScanError, match="cannot safely read linked.py"):
        scan_python_sources(repo, namespace="n")

    repo2 = _repo(tmp_path / "repo2", {"pkg/module.py": "def safe():\n    return 1\n"})
    (repo2 / "pkg" / "module.py").unlink()
    (repo2 / "pkg").rmdir()
    (repo2 / "pkg").symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(SourceScanError, match="cannot safely read pkg/module.py"):
        scan_python_sources(repo2, namespace="n")


def test_scan_rejects_oversized_source(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from acg import source_scan

    repo = _repo(tmp_path / "repo", {"large.py": "value = 'too large'\n"})
    monkeypatch.setattr(source_scan, "MAX_SOURCE_FILE_BYTES", 8)
    with pytest.raises(SourceScanError, match="exceeds 8 bytes: large.py"):
        source_scan.scan_python_sources(repo, namespace="n")


def test_scan_rejects_output_record_over_validator_line_limit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from acg import source_scan

    repo = _repo(tmp_path / "repo", {"main.py": "def small():\n    return 1\n"})
    monkeypatch.setattr(source_scan, "MAX_JSONL_LINE_BYTES", 32)
    with pytest.raises(SourceScanError, match="generated graph record exceeds 32 bytes"):
        source_scan.scan_python_sources(repo, namespace="n")


def test_scan_cli_preserves_old_output_when_source_parse_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo(tmp_path / "repo", {"main.py": "def ok():\n    return 1\n"})
    output = tmp_path / "graph.jsonl"
    output.write_text("existing complete graph\n", encoding="utf-8")
    (repo / "main.py").write_text("def broken(:\n", encoding="utf-8")

    result = main([
        "scan-python", "--repo", str(repo), "--namespace", "n", "--out", str(output),
    ])

    captured = capsys.readouterr()
    assert result == 2
    assert "cannot parse main.py" in captured.err
    assert output.read_text(encoding="utf-8") == "existing complete graph\n"


def test_scan_cli_refuses_to_replace_a_tracked_python_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = _repo(tmp_path / "repo", {"main.py": "def ok():\n    return 1\n"})
    original = (repo / "main.py").read_bytes()
    result = main([
        "scan-python", "--repo", str(repo), "--namespace", "n", "--out", str(repo / "main.py"),
    ])
    assert result == 2
    assert "must not replace a tracked Python or JavaScript/TypeScript source file" in capsys.readouterr().err
    assert (repo / "main.py").read_bytes() == original
