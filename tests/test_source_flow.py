from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest

from acg.cli import main
from acg.source_flow import (
    SourceFlowError,
    ensure_flow_output_safe,
    scan_python_flows,
    write_flow_report,
)


def _repo(path: Path, files: dict[str, str]) -> Path:
    path.mkdir(parents=True)
    subprocess.run(["git", "init", "-q"], cwd=path, check=True, capture_output=True)
    for relative, content in files.items():
        target = path / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    subprocess.run(["git", "add", "--all"], cwd=path, check=True, capture_output=True)
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=Flow Fixture",
            "-c",
            "user.email=flow@example.invalid",
            "commit",
            "-qm",
            "fixture",
        ],
        cwd=path,
        check=True,
        capture_output=True,
    )
    return path


def _rules(
    path: Path, *, sources: list[dict] | None = None, sinks: list[dict] | None = None
) -> Path:
    path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "sources": sources or [{"id": "stdin", "call": "input"}],
                "sinks": sinks
                or [{"id": "shell", "call": "os.system", "arguments": [0]}],
            }
        ),
        encoding="utf-8",
    )
    return path


def test_flow_report_finds_interprocedural_source_to_sink_and_keeps_provenance(
    tmp_path: Path,
) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": (
                "import os\n"
                "def run_command(value):\n"
                "    os.system(value)\n\n"
                "def main():\n"
                "    command = input()\n"
                "    run_command(command)\n"
            ),
        },
    )
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))

    assert report["finding_count"] == 1
    finding = report["findings"][0]
    assert finding["source"] == {
        "rule_id": "stdin",
        "call": "input",
        "path": "main.py",
        "line": 6,
    }
    assert finding["sink"] == {
        "rule_id": "shell",
        "call": "os.system",
        "path": "main.py",
        "line": 3,
        "argument": 0,
        "argument_uncertain": False,
    }
    assert [step["kind"] for step in finding["via"]] == ["assign", "call"]
    assert finding["trace_truncated"] is False


def test_flow_finds_nested_source_and_sink_call(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": "import os\ndef main():\n    os.system(input())\n",
        },
    )
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))
    assert report["finding_count"] == 1
    assert report["findings"][0]["source"]["line"] == 3
    assert report["findings"][0]["sink"]["line"] == 3


def test_flow_follows_source_reachable_function_wrappers(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": (
                "import os\n"
                "def read_value():\n"
                "    return input()\n"
                "def wrap_value():\n"
                "    return read_value()\n"
                "def main():\n"
                "    os.system(wrap_value())\n"
            ),
        },
    )
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))

    assert report["finding_count"] == 1
    finding = report["findings"][0]
    assert finding["source"]["call"] == "input"
    assert finding["source"]["line"] == 3
    assert finding["sink"]["call"] == "os.system"
    assert finding["sink"]["line"] == 7


def test_flow_reachability_includes_function_default_calls(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": (
                "import os\n"
                "def read_value():\n"
                "    return input()\n"
                "def wrap_value(value=read_value()):\n"
                "    return value\n"
                "def main():\n"
                "    os.system(wrap_value())\n"
            ),
        },
    )
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))

    assert report["finding_count"] == 1
    finding = report["findings"][0]
    assert finding["source"]["call"] == "input"
    assert finding["source"]["line"] == 3
    assert finding["sink"]["call"] == "os.system"
    assert finding["sink"]["line"] == 7


def test_flow_tracks_method_receiver_and_branch_union(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": (
                "import os\n"
                "def main(flag):\n"
                "    if flag:\n"
                "        command = input()\n"
                "    else:\n"
                "        command = 'safe'\n"
                "    command = command.strip()\n"
                "    os.system(command)\n"
            ),
        },
    )
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))
    assert report["finding_count"] == 1
    assert report["findings"][0]["sink"]["line"] == 8


def test_flow_tracks_source_returned_by_local_function(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": (
                "import os\n"
                "def read_value():\n"
                "    return input()\n"
                "def main():\n"
                "    os.system(read_value())\n"
            ),
        },
    )
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))
    assert report["finding_count"] == 1
    assert report["findings"][0]["source"]["line"] == 3
    assert report["findings"][0]["sink"]["line"] == 5


def test_flow_checks_class_method_bodies_without_resolving_method_dispatch(
    tmp_path: Path,
) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": (
                "import os\n"
                "class Worker:\n"
                "    def run(self):\n"
                "        os.system(input())\n"
            ),
        },
    )
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))
    assert report["finding_count"] == 1
    assert report["findings"][0]["sink"]["line"] == 4


@pytest.mark.parametrize(
    ("body", "call_site", "expected_status"),
    [
        (
            "def run(*commands):\n    os.system(commands[0])\n",
            "run(input())",
            "within_limits",
        ),
        (
            "def run(**options):\n    os.system(options['command'])\n",
            "run(command=input())",
            "within_limits",
        ),
        (
            "def run(*commands):\n    os.system(commands[0])\n",
            "run(*[input()])",
            "incomplete",
        ),
        (
            "def run(**options):\n    os.system(options['command'])\n",
            "run(**{'command': input()})",
            "incomplete",
        ),
    ],
)
def test_flow_binds_variadic_function_arguments(
    tmp_path: Path, body: str, call_site: str, expected_status: str
) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": f"import os\n{body}def main():\n    {call_site}\n",
        },
    )
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))
    assert report["finding_count"] == 1
    assert report["analysis_status"] == expected_status


def test_flow_tracks_configured_sink_keyword_arguments(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": "def main():\n    cursor.execute(sql=input())\n",
        },
    )
    rules = _rules(
        tmp_path / "rules.json",
        sinks=[{"id": "sql", "call": "cursor.execute", "keywords": ["sql"]}],
    )
    report = scan_python_flows(repo, rules)
    assert report["finding_count"] == 1
    assert report["findings"][0]["sink"]["keyword"] == "sql"


def test_flow_marks_starred_sink_argument_as_uncertain(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": "import os\ndef main():\n    os.system(*[input()])\n",
        },
    )
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))
    assert report["finding_count"] == 1
    assert report["findings"][0]["sink"]["argument_uncertain"] is True
    assert report["analysis_status"] == "incomplete"


def test_flow_omits_unrelated_source_and_constant_sink(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": "import os\ndef main():\n    ignored = input()\n    os.system('fixed command')\n",
        },
    )
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))
    assert report["findings"] == []


def test_flow_omits_source_when_both_branches_replace_it_with_constants(
    tmp_path: Path,
) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": (
                "import os\n"
                "def main(flag):\n"
                "    command = input()\n"
                "    if flag:\n"
                "        command = 'safe one'\n"
                "    else:\n"
                "        command = 'safe two'\n"
                "    os.system(command)\n"
            ),
        },
    )
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))
    assert report["findings"] == []


def test_flow_keeps_copy_when_original_name_is_overwritten(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": (
                "import os\n"
                "def main():\n"
                "    original = input()\n"
                "    copy = original\n"
                "    original = 'safe'\n"
                "    os.system(copy)\n"
            ),
        },
    )
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))
    assert report["finding_count"] == 1


def test_annotation_without_value_does_not_clear_taint(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": (
                "import os\n"
                "def main():\n"
                "    command = input()\n"
                "    command: str\n"
                "    os.system(command)\n"
            ),
        },
    )
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))
    assert report["finding_count"] == 1


def test_named_expression_assigns_taint_and_delete_clears_it(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": (
                "import os\n"
                "def main():\n"
                "    if (command := input()):\n"
                "        os.system(command)\n"
                "    del command\n"
                "    os.system(command)\n"
            ),
        },
    )
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))
    assert report["finding_count"] == 1
    assert report["findings"][0]["sink"]["line"] == 4


def test_try_handler_path_keeps_preexisting_taint(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": (
                "import os\n"
                "def main(flag):\n"
                "    command = input()\n"
                "    try:\n"
                "        if flag:\n"
                "            command = 'safe'\n"
                "    except Exception:\n"
                "        pass\n"
                "    os.system(command)\n"
            ),
        },
    )
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))
    assert report["finding_count"] == 1


def test_try_else_does_not_use_handler_only_taint(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": (
                "import os\n"
                "def main():\n"
                "    try:\n"
                "        command = 'safe'\n"
                "    except Exception:\n"
                "        command = input()\n"
                "    else:\n"
                "        os.system(command)\n"
            ),
        },
    )
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))
    assert report["findings"] == []


def test_try_else_is_not_scanned_after_unconditional_return(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": (
                "import os\n"
                "def main():\n"
                "    try:\n"
                "        command = 'safe'\n"
                "        return\n"
                "    except Exception:\n"
                "        pass\n"
                "    else:\n"
                "        os.system(input())\n"
            ),
        },
    )
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))
    assert report["findings"] == []


def test_taint_created_before_raise_reaches_exception_handler(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": (
                "import os\n"
                "def main():\n"
                "    try:\n"
                "        command = input()\n"
                "        raise ValueError()\n"
                "    except ValueError:\n"
                "        os.system(command)\n"
            ),
        },
    )
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))
    assert report["finding_count"] == 1


def test_exception_target_deletion_clears_prior_taint(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": (
                "import os\n"
                "def main():\n"
                "    command = input()\n"
                "    try:\n"
                "        raise ValueError()\n"
                "    except ValueError as command:\n"
                "        pass\n"
                "    os.system(command)\n"
            ),
        },
    )
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))
    assert report["findings"] == []


def test_source_in_omitted_function_default_reaches_sink(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": (
                "import os\n"
                "def run(command=input()):\n"
                "    os.system(command)\n"
                "def main():\n"
                "    run()\n"
            ),
        },
    )
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))
    assert report["finding_count"] == 1
    assert report["findings"][0]["source"]["line"] == 2


def test_handler_joins_taint_from_before_later_overwrite(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": (
                "import os\n"
                "def main():\n"
                "    try:\n"
                "        command = input()\n"
                "        risky()\n"
                "        command = 'safe'\n"
                "    except Exception:\n"
                "        os.system(command)\n"
            ),
        },
    )
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))
    assert report["finding_count"] == 1
    assert report["findings"][0]["sink"]["line"] == 8


def test_function_default_reads_tainted_module_value(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": (
                "import os\n"
                "command = input()\n"
                "def run(value=command):\n"
                "    os.system(value)\n"
                "run()\n"
            ),
        },
    )
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))
    assert report["finding_count"] == 1
    assert report["findings"][0]["source"]["line"] == 2


def test_sink_in_function_default_is_checked_at_definition(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": (
                "import os\ndef wrapper(value=os.system(input())):\n    pass\n"
            ),
        },
    )
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))
    assert report["finding_count"] == 1
    assert report["findings"][0]["sink"]["line"] == 2


def test_handler_sees_taint_before_later_named_expression_overwrite(
    tmp_path: Path,
) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": (
                "import os\n"
                "def main():\n"
                "    try:\n"
                "        (command := input(), risky(), command := 'safe')\n"
                "    except Exception:\n"
                "        os.system(command)\n"
            ),
        },
    )
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))
    assert report["finding_count"] == 1
    assert report["findings"][0]["sink"]["line"] == 6


def test_outer_handler_sees_exception_state_from_nested_try(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": (
                "import os\n"
                "def main():\n"
                "    command = 'safe'\n"
                "    try:\n"
                "        try:\n"
                "            command = input()\n"
                "            raise ValueError()\n"
                "        finally:\n"
                "            pass\n"
                "    except ValueError:\n"
                "        os.system(command)\n"
            ),
        },
    )
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))
    assert report["finding_count"] == 1
    assert report["findings"][0]["sink"]["line"] == 11


def test_nested_handler_exception_target_is_cleared_before_outer_handler(
    tmp_path: Path,
) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": (
                "import os\n"
                "def main():\n"
                "    command = input()\n"
                "    try:\n"
                "        try:\n"
                "            raise ValueError()\n"
                "        except ValueError as command:\n"
                "            raise RuntimeError()\n"
                "    except RuntimeError:\n"
                "        os.system(command)\n"
            ),
        },
    )
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))
    assert report["findings"] == []
    assert report["analysis_status"] == "incomplete"
    assert any(
        "nested typed handlers" in reason
        for reason in report["analysis_incomplete_reasons"]
    )


def test_match_capture_tracks_subject_taint(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": (
                "import os\n"
                "def main():\n"
                "    command = input()\n"
                "    match command:\n"
                "        case value:\n"
                "            os.system(value)\n"
            ),
        },
    )
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))
    assert report["finding_count"] == 1


def test_unconditional_wildcard_match_can_clear_taint(tmp_path: Path) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": (
                "import os\n"
                "def main(subject):\n"
                "    command = input()\n"
                "    match subject:\n"
                "        case _:\n"
                "            command = 'safe'\n"
                "    os.system(command)\n"
            ),
        },
    )
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))
    assert report["findings"] == []


def test_unknown_calls_preserve_taint_without_claiming_sanitization(
    tmp_path: Path,
) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": "import os\ndef main():\n    value = unknown_transform(input())\n    os.system(value)\n",
        },
    )
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))
    assert report["finding_count"] == 1


def test_recursive_calls_stop_at_a_bounded_point(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": (
                "import os\n"
                "def recurse(value):\n"
                "    if value:\n"
                "        recurse(value)\n"
                "    os.system(value)\n"
                "def main():\n"
                "    recurse(input())\n"
            ),
        },
    )
    rules = _rules(tmp_path / "rules.json")
    report = scan_python_flows(repo, rules)
    assert report["finding_count"] == 1
    assert report["stats"]["recursive_calls_skipped"] >= 1
    assert report["analysis_status"] == "incomplete"
    output = tmp_path / "recursive-report.json"
    assert (
        main(
            [
                "audit-python-flows",
                "--repo",
                str(repo),
                "--rules",
                str(rules),
                "--out",
                str(output),
            ]
        )
        == 3
    )
    assert (
        json.loads(output.read_text(encoding="utf-8"))["analysis_status"]
        == "incomplete"
    )
    assert json.loads(capsys.readouterr().out)["analysis_status"] == "incomplete"


def test_duplicate_local_function_name_marks_analysis_incomplete(
    tmp_path: Path,
) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": (
                "import os\n"
                "def transform(value):\n    return value\n"
                "def transform(value):\n    return value.strip()\n"
                "def main():\n    os.system(transform(input()))\n"
            ),
        },
    )
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))
    assert report["finding_count"] == 1
    assert report["analysis_status"] == "incomplete"
    assert any(
        "duplicate top-level function names" in reason
        for reason in report["analysis_incomplete_reasons"]
    )


def test_call_depth_limit_marks_report_incomplete(tmp_path: Path) -> None:
    functions = [
        f"def step_{index}(value):\n    return step_{index + 1}(value)\n"
        for index in range(18)
    ]
    functions.append("def step_18(value):\n    os.system(value)\n")
    functions.append("def main():\n    step_0(input())\n")
    repo = _repo(tmp_path / "repo", {"main.py": "import os\n" + "".join(functions)})
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))
    assert report["finding_count"] == 0
    assert report["stats"]["call_depth_limits"] > 0
    assert report["analysis_status"] == "incomplete"


def test_reports_are_deterministic_and_do_not_include_source_text(
    tmp_path: Path,
) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": (
                "import os\n"
                "# PRIVATE_SENTINEL_MUST_NOT_APPEAR_IN_REPORT\n"
                "def main():\n"
                "    secret_text = input()\n"
                "    os.system(secret_text)\n"
            ),
        },
    )
    rules = _rules(tmp_path / "rules.json")
    first = scan_python_flows(repo, rules)
    second = scan_python_flows(repo, rules)
    assert json.dumps(first, sort_keys=True) == json.dumps(second, sort_keys=True)
    assert "PRIVATE_SENTINEL_MUST_NOT_APPEAR_IN_REPORT" not in json.dumps(first)


def test_invalid_rule_file_is_rejected(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "repo", {"main.py": "pass\n"})
    rules = tmp_path / "bad.json"
    rules.write_text('{"schema_version": 1, "schema_version": 1}', encoding="utf-8")
    with pytest.raises(SourceFlowError, match="duplicate rule key"):
        scan_python_flows(repo, rules)


def test_invalid_sink_argument_is_rejected(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "repo", {"main.py": "pass\n"})
    rules = _rules(
        tmp_path / "bad.json",
        sinks=[{"id": "shell", "call": "os.system", "arguments": [True]}],
    )
    with pytest.raises(SourceFlowError, match="positional indexes"):
        scan_python_flows(repo, rules)


def test_source_and_sink_ids_must_be_unique_across_rule_types(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "repo", {"main.py": "pass\n"})
    rules = _rules(
        tmp_path / "bad.json",
        sources=[{"id": "same", "call": "input"}],
        sinks=[{"id": "same", "call": "os.system", "arguments": [0]}],
    )
    with pytest.raises(SourceFlowError, match="unique across sources and sinks"):
        scan_python_flows(repo, rules)


def test_cli_writes_atomic_report_and_protects_tracked_source(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": "import os\ndef main():\n    os.system(input())\n",
        },
    )
    rules = _rules(tmp_path / "rules.json")
    output = tmp_path / "report.json"
    assert (
        main(
            [
                "audit-python-flows",
                "--repo",
                str(repo),
                "--rules",
                str(rules),
                "--out",
                str(output),
            ]
        )
        == 0
    )
    assert json.loads(output.read_text(encoding="utf-8"))["finding_count"] == 1
    assert json.loads(capsys.readouterr().out)["finding_count"] == 1
    prior_output = output.read_bytes()
    assert (
        main(
            [
                "audit-python-flows",
                "--repo",
                str(repo),
                "--rules",
                str(rules),
                "--out",
                str(output),
            ]
        )
        == 2
    )
    assert output.read_bytes() == prior_output
    second_output = tmp_path / "second-report.json"
    assert (
        main(
            [
                "audit-python-flows",
                "--repo",
                str(repo),
                "--rules",
                str(rules),
                "--out",
                str(second_output),
            ]
        )
        == 0
    )
    capsys.readouterr()

    original = (repo / "main.py").read_bytes()
    assert (
        main(
            [
                "audit-python-flows",
                "--repo",
                str(repo),
                "--rules",
                str(rules),
                "--out",
                str(repo / "main.py"),
            ]
        )
        == 2
    )
    assert (repo / "main.py").read_bytes() == original

    rules_before = rules.read_bytes()
    assert (
        main(
            [
                "audit-python-flows",
                "--repo",
                str(repo),
                "--rules",
                str(rules),
                "--out",
                str(rules),
            ]
        )
        == 2
    )
    assert rules.read_bytes() == rules_before


def test_report_writer_rejects_unrelated_file_and_symlink(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "repo", {"main.py": "pass\n"})
    report = scan_python_flows(repo, _rules(tmp_path / "rules.json"))
    unrelated = tmp_path / "notes.txt"
    unrelated.write_text("keep this file", encoding="utf-8")
    with pytest.raises(SourceFlowError, match="output path already exists"):
        write_flow_report(unrelated, report)
    assert unrelated.read_text(encoding="utf-8") == "keep this file"

    symlink = tmp_path / "report-link.json"
    target = tmp_path / "target.json"
    target.write_text("keep target", encoding="utf-8")
    symlink.symlink_to(target)
    with pytest.raises(SourceFlowError, match="output path already exists"):
        write_flow_report(symlink, report)
    assert target.read_text(encoding="utf-8") == "keep target"


def test_pinned_report_parent_ignores_symlink_replacement(tmp_path: Path) -> None:
    repo = _repo(tmp_path / "repo", {"main.py": "pass\n"})
    rules = _rules(tmp_path / "rules.json")
    report = scan_python_flows(repo, rules)
    intended = tmp_path / "intended"
    redirected = tmp_path / "redirected"
    intended.mkdir()
    redirected.mkdir()
    route = tmp_path / "route"
    route.symlink_to(intended, target_is_directory=True)

    with ensure_flow_output_safe(
        repo, route / "report.json", rules_path=rules
    ) as target:
        route.unlink()
        route.symlink_to(redirected, target_is_directory=True)
        write_flow_report(target, report)

    assert (intended / "report.json").is_file()
    assert not (redirected / "report.json").exists()


def test_scan_does_not_execute_project_code(tmp_path: Path) -> None:
    marker = tmp_path / "executed.txt"
    repo = _repo(
        tmp_path / "repo",
        {
            "main.py": f"from pathlib import Path\nPath({str(marker)!r}).write_text('ran')\n",
        },
    )
    scan_python_flows(repo, _rules(tmp_path / "rules.json"))
    assert not marker.exists()
