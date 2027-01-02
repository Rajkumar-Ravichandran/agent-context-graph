from __future__ import annotations

import json
import socket
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from acg.cli import main
from acg.context import build_context
from acg.http_server import run_http
from acg.ingest import ingest_batch
from acg.store import GraphStore


def _store(path: Path) -> GraphStore:
    store = GraphStore(path)
    store.init_schema()
    ingest_batch(
        store,
        [
            {
                "id": "doc:large-root",
                "kind": "doc",
                "label": "payments incident root",
                "props": {"details": "é" * 1400},
            },
            {
                "id": "doc:small-middle",
                "kind": "doc",
                "label": "payments retry instructions",
                "props": {"details": "short"},
            },
            {
                "id": "doc:small-leaf",
                "kind": "doc",
                "label": "payments escalation instructions",
                "props": {"details": "short"},
            },
            {
                "record_type": "edge",
                "id": "supports:root-middle",
                "src_id": "doc:large-root",
                "dst_id": "doc:small-middle",
                "rel_type": "SUPPORTED_BY",
            },
            {
                "record_type": "edge",
                "id": "supports:middle-leaf",
                "src_id": "doc:small-middle",
                "dst_id": "doc:small-leaf",
                "rel_type": "SUPPORTED_BY",
            },
        ],
        namespace="demo",
    )
    return store


def _canonical_size(payload: dict) -> int:
    return len(
        json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode("utf-8")
    )


def test_budget_is_exact_and_keeps_only_complete_graph_records(tmp_path):
    store = _store(tmp_path / "budget.db")
    default = build_context(
        store,
        namespace="demo",
        task="payments incident retry",
        start_id="doc:large-root",
        max_depth=2,
        use_embedding=True,
    )
    budgeted = build_context(
        store,
        namespace="demo",
        task="payments incident retry",
        start_id="doc:large-root",
        max_depth=2,
        use_embedding=True,
        max_context_bytes=1000,
    )
    report = budgeted["context_budget"]
    ids = {row["node"]["id"] for row in budgeted["nodes"]}

    assert "context_budget" not in default
    assert all("embedding" in row["node"] for row in default["nodes"])
    assert report["max_bytes"] == 1000
    assert report["serialized_bytes"] == _canonical_size(budgeted)
    assert report["serialized_bytes"] <= report["max_bytes"]
    assert report["nodes_omitted"] == 3 - len(budgeted["nodes"])
    assert report["edges_omitted"] == 2 - len(budgeted["edges"])
    assert report["node_embedding_payloads_removed"] == len(budgeted["nodes"])
    assert "omitted_node_ids" not in report
    assert "doc:large-root" not in ids
    assert "doc:small-middle" in ids
    assert [row["node"]["id"] for row in budgeted["nodes"]] == [
        node_id
        for node_id in (row["node"]["id"] for row in default["nodes"])
        if node_id in ids
    ]
    assert set(budgeted["seeds"]) <= ids
    assert all(
        edge["src_id"] in ids and edge["dst_id"] in ids for edge in budgeted["edges"]
    )
    assert all("embedding" not in row["node"] for row in budgeted["nodes"])


def test_recoverable_budget_lists_omitted_ids_for_full_node_lookup(tmp_path):
    store = _store(tmp_path / "recoverable-budget.db")
    budgeted = build_context(
        store,
        namespace="demo",
        task="payments incident retry",
        start_id="doc:large-root",
        max_depth=2,
        max_context_bytes=1000,
        include_omitted_node_ids=True,
    )

    report = budgeted["context_budget"]
    assert "doc:large-root" in report["omitted_node_ids"]
    assert report["nodes_omitted"] == len(report["omitted_node_ids"])
    assert report["serialized_bytes"] == _canonical_size(budgeted)
    assert report["serialized_bytes"] <= report["max_bytes"]
    recovered = store.get_node("demo", "doc:large-root")
    assert recovered is not None
    assert recovered["props"]["details"] == "é" * 1400

    assert main(
        [
            "context",
            "--db",
            str(tmp_path / "recoverable-budget.db"),
            "--namespace",
            "demo",
            "--task",
            "payments incident retry",
            "--from",
            "doc:large-root",
            "--max-context-bytes",
            "1000",
            "--include-omitted-node-ids",
        ]
    ) == 0


def test_recoverable_budget_requires_a_byte_cap(tmp_path):
    store = _store(tmp_path / "recoverable-budget-validation.db")
    with pytest.raises(ValueError, match="requires max_context_bytes"):
        build_context(
            store,
            namespace="demo",
            task="payments incident retry",
            include_omitted_node_ids=True,
        )


def test_recoverable_budget_lists_nodes_beyond_the_normal_result_limit(tmp_path):
    store = _store(tmp_path / "recoverable-limit.db")
    full = build_context(
        store,
        namespace="demo",
        task="payments incident retry",
        start_id="doc:large-root",
        max_depth=2,
    )
    budgeted = build_context(
        store,
        namespace="demo",
        task="payments incident retry",
        start_id="doc:large-root",
        max_depth=2,
        limit=1,
        max_context_bytes=5000,
        include_omitted_node_ids=True,
    )

    retained_ids = {row["node"]["id"] for row in budgeted["nodes"]}
    full_ids = {row["node"]["id"] for row in full["nodes"]}
    omitted_ids = budgeted["context_budget"]["omitted_node_ids"]
    assert set(omitted_ids) == full_ids - retained_ids
    assert budgeted["context_budget"]["nodes_omitted"] == len(omitted_ids)
    assert budgeted["context_budget"]["serialized_bytes"] <= 5000


def test_unbudgeted_output_is_unchanged_when_option_is_omitted_or_none(tmp_path):
    store = _store(tmp_path / "unbudgeted.db")
    args = {
        "namespace": "demo",
        "task": "",
        "start_id": "doc:large-root",
        "max_depth": 2,
        "use_embedding": True,
    }
    default = build_context(store, **args)
    explicit_none = build_context(store, **args, max_context_bytes=None)

    assert json.dumps(default, sort_keys=True) == json.dumps(
        explicit_none, sort_keys=True
    )


@pytest.mark.parametrize("value", [0, -1, True, 1.5, "1000"])
def test_invalid_context_byte_budget_is_rejected(tmp_path, value):
    store = _store(tmp_path / f"invalid-{value}.db")
    with pytest.raises(ValueError, match="max_context_bytes"):
        build_context(
            store,
            namespace="demo",
            task="",
            start_id="doc:large-root",
            max_context_bytes=value,
        )


def test_too_small_budget_returns_clear_error(tmp_path):
    store = _store(tmp_path / "tiny.db")
    with pytest.raises(ValueError, match="too small for context metadata"):
        build_context(
            store,
            namespace="demo",
            task="",
            start_id="doc:large-root",
            max_context_bytes=10,
        )


def test_omission_counts_include_nodes_hidden_by_normal_limit(tmp_path):
    store = _store(tmp_path / "limit.db")
    payload = build_context(
        store,
        namespace="demo",
        task="",
        start_id="doc:large-root",
        max_depth=2,
        limit=1,
        max_context_bytes=10000,
    )

    assert payload["context_budget"]["nodes_omitted"] == 2
    assert payload["context_budget"]["edges_omitted"] == 2
    assert payload["context_budget"]["serialized_bytes"] == _canonical_size(payload)


def test_cli_accepts_context_byte_budget(tmp_path, capsys):
    db = tmp_path / "cli.db"
    _store(db)
    assert (
        main(
            [
                "context",
                "--db",
                str(db),
                "--namespace",
                "demo",
                "--from",
                "doc:large-root",
                "--max-context-bytes",
                "1000",
            ]
        )
        == 0
    )
    output = capsys.readouterr().out
    payload = json.loads(output)
    assert payload["context_budget"]["serialized_bytes"] == _canonical_size(payload)
    assert payload["context_budget"]["serialized_bytes"] <= 1000
    output_bytes = len(output.rstrip("\n").encode("utf-8"))
    assert output_bytes == payload["context_budget"]["serialized_bytes"]


def test_http_accepts_and_validates_context_byte_budget(tmp_path):
    store = _store(tmp_path / "http.db")
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    thread = threading.Thread(
        target=run_http,
        kwargs={
            "store": store,
            "host": "127.0.0.1",
            "port": port,
            "default_namespace": "demo",
        },
        daemon=True,
    )
    thread.start()
    time.sleep(0.15)
    url = (
        f"http://127.0.0.1:{port}/v1/context?from=doc%3Alarge-root"
        "&max_context_bytes=1000&include_omitted_node_ids=true"
    )
    with urllib.request.urlopen(url, timeout=3) as response:
        body = response.read()
        payload = json.loads(body)
    assert len(body) == payload["context_budget"]["serialized_bytes"]
    assert payload["context_budget"]["serialized_bytes"] <= 1000
    assert "doc:large-root" in payload["context_budget"]["omitted_node_ids"]
    with urllib.request.urlopen(
        f"http://127.0.0.1:{port}/v1/node?namespace=demo&id=doc%3Alarge-root",
        timeout=3,
    ) as response:
        recovered = json.loads(response.read())["node"]
    assert recovered["props"]["details"] == "é" * 1400

    with pytest.raises(urllib.error.HTTPError) as error:
        urllib.request.urlopen(
            f"http://127.0.0.1:{port}/v1/context?from=doc%3Alarge-root&max_context_bytes=bad",
            timeout=3,
        )
    assert error.value.code == 400
