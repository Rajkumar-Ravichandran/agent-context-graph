from __future__ import annotations

import json

import pytest

from acg.bench import run_context_budget_bench
from acg.cli import main


def test_context_budget_bench_reports_recall_and_exact_caps(capsys) -> None:
    assert main(["bench-context-budget", "--budgets", "1024,2048,4096"]) == 0
    result = json.loads(capsys.readouterr().out)

    assert result["benchmark"] == "acg-context-budget-recall"
    assert result["mode"] == "deterministic FTS and graph retrieval, no model calls"
    assert "not generated answer quality" in result["scope"]
    assert result["budgets"] == [1024, 2048, 4096]
    assert result["fixture_count"] >= 7
    assert set(result["macro_recall_at_gold"]) == {"1024", "2048", "4096"}

    for fixture_id, budget_rows in result["fixtures"].items():
        recalls = []
        for budget in result["budgets"]:
            row = budget_rows[str(budget)]
            assert row["serialized_bytes"] <= budget, fixture_id
            assert row["gold_count"] == len(row["hits"]) + len(row["misses"])
            assert row["recall_at_gold"] == round(
                len(row["hits"]) / row["gold_count"], 4
            )
            recalls.append(row["recall_at_gold"])
        assert recalls == sorted(recalls), fixture_id


@pytest.mark.parametrize(
    "budgets",
    [[], [0], [-1], [True], [1.5], [512, 512]],
)
def test_context_budget_bench_rejects_invalid_budgets(budgets) -> None:
    with pytest.raises(ValueError, match="context budget"):
        run_context_budget_bench(budgets)


def test_context_budget_cli_rejects_non_integer_budget(capsys) -> None:
    assert main(["bench-context-budget", "--budgets", "512,large"]) == 2
    assert "comma-separated positive integers" in capsys.readouterr().err
