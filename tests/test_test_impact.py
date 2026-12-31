from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from acg.test_impact import TestImpactError, _is_test_path, build_test_impact_report


def _git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=repo, check=True, capture_output=True, text=True
    )
    return result.stdout.strip()


def _repo(path: Path, files: dict[str, str]) -> Path:
    path.mkdir(parents=True)
    _git(path, "init", "-q")
    for relative, content in files.items():
        target = path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    _git(path, "add", "--all")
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
        capture_output=True,
    )
    return path


def _linked_repo(tmp_path: Path) -> tuple[Path, str]:
    repo = _repo(
        tmp_path / "repo",
        {
            "src/pkg/__init__.py": "",
            "src/pkg/core.py": "def changed():\n    return 1\n",
            "src/pkg/app.py": (
                "from pkg.core import changed\n\ndef wrapper():\n    return changed()\n"
            ),
            "tests/test_app.py": (
                "from pkg.app import wrapper\n\n"
                "def test_wrapper():\n    assert wrapper() == 1\n"
            ),
        },
    )
    base = _git(repo, "rev-parse", "HEAD")
    (repo / "src/pkg/core.py").write_text(
        "def changed():\n    return 2\n",
        encoding="utf-8",
    )
    return repo, base


def test_reports_transitive_test_caller_with_explicit_evidence(tmp_path: Path) -> None:
    repo, base = _linked_repo(tmp_path)

    report = build_test_impact_report(repo, base=base)

    assert report["changed_files"] == [{"path": "src/pkg/core.py", "status": "M"}]
    assert report["test_candidates"] == [
        {
            "path": "tests/test_app.py",
            "reasons": [
                "CALLS graph reaches function pkg.app.wrapper",
                "IMPORTS graph reaches function pkg.app.wrapper",
            ],
            "dependency_paths": [
                {
                    "changed_source": "src/pkg/core.py",
                    "symbols": [
                        "function tests.test_app.test_wrapper",
                        "function pkg.app.wrapper",
                        "function pkg.core.changed",
                    ],
                    "relationships": ["CALLS", "CALLS"],
                }
            ],
        }
    ]
    assert report["full_suite_recommended"] is True
    assert report["full_suite_reasons"] == []
    assert any("does not prove" in item for item in report["analysis_limits"])


def test_test_path_detection_rejects_docs_and_source_modules() -> None:
    assert _is_test_path("tests/test_impact.py")
    assert _is_test_path("test_smoke.py")
    assert not _is_test_path("docs/TEST_IMPACT.md")
    assert not _is_test_path("src/acg/test_impact.py")


def test_changed_test_file_is_always_included(tmp_path: Path) -> None:
    repo, base = _linked_repo(tmp_path)
    test_file = repo / "tests/test_app.py"
    test_file.write_text(
        test_file.read_text(encoding="utf-8") + "\n# changed\n", encoding="utf-8"
    )

    report = build_test_impact_report(repo, base=base)

    candidate = next(
        row for row in report["test_candidates"] if row["path"] == "tests/test_app.py"
    )
    assert "changed test file" in candidate["reasons"]
    assert {row["path"] for row in report["changed_files"]} == {
        "src/pkg/core.py",
        "tests/test_app.py",
    }


def test_untracked_python_and_non_python_changes_recommend_full_suite(
    tmp_path: Path,
) -> None:
    repo, base = _linked_repo(tmp_path)
    (repo / "new_test.py").write_text(
        "def test_new():\n    assert True\n", encoding="utf-8"
    )
    (repo / "settings.toml").write_text("[tool]\n", encoding="utf-8")

    report = build_test_impact_report(repo, base=base)

    assert {row["path"] for row in report["test_candidates"]} >= {
        "new_test.py",
        "tests/test_app.py",
    }
    assert "new_test.py" in report["full_suite_reasons"][0] or any(
        "untracked Python" in reason for reason in report["full_suite_reasons"]
    )
    assert any("non-Python" in reason for reason in report["full_suite_reasons"])


def test_unmapped_changed_source_recommends_full_suite(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "repo", {"isolated.py": "VALUE = 1\n"})
    base = _git(repo, "rev-parse", "HEAD")
    (repo / "isolated.py").write_text("VALUE = 2\n", encoding="utf-8")

    report = build_test_impact_report(repo, base=base)

    assert report["test_candidates"] == []
    assert any("no linked" in reason for reason in report["full_suite_reasons"])


def test_deleted_source_uses_filename_hint_and_recommends_full_suite(
    tmp_path: Path,
) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "app.py": "def run():\n    return 1\n",
            "tests/test_app.py": "def test_run():\n    assert True\n",
        },
    )
    base = _git(repo, "rev-parse", "HEAD")
    (repo / "app.py").unlink()

    report = build_test_impact_report(repo, base=base)

    assert report["changed_files"] == [{"path": "app.py", "status": "D"}]
    assert report["test_candidates"] == [
        {
            "path": "tests/test_app.py",
            "reasons": ["test filename matches app.py"],
            "dependency_paths": [],
        }
    ]
    assert any(
        "deleted or unscanned" in reason for reason in report["full_suite_reasons"]
    )


def test_rejects_invalid_base_ref(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "repo", {"app.py": "VALUE = 1\n"})

    with pytest.raises(TestImpactError, match="git rev-parse"):
        build_test_impact_report(repo, base="missing-ref")


def test_cli_prints_json_report(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from acg.cli import main

    repo, base = _linked_repo(tmp_path)

    result = main(["test-impact", "--repo", str(repo), "--base", base])

    assert result == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["schema_version"] == "acg-test-impact-v1"
    assert payload["test_candidates"][0]["path"] == "tests/test_app.py"
