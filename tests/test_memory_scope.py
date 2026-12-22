from __future__ import annotations

import json
import socket
from urllib.parse import quote

import pytest

from acg.cli import main
from acg.context import build_context
from acg.http_server import run_http
from acg.ingest import ingest_batch
from acg.store import GraphStore


def scoped_store(path) -> GraphStore:
    store = GraphStore(path)
    store.init_schema()
    ingest_batch(
        store,
        [
            {
                "id": "memory:payments-prod",
                "kind": "memory",
                "label": "Payments retry timeout escalation procedure",
                "props": {"scope": {"domain": "payments", "stage": "prod"}},
            },
            {
                "id": "memory:payments-stage",
                "kind": "memory",
                "label": "Payments retry timeout escalation procedure",
                "props": {"scope": {"domain": "payments", "stage": "staging"}},
            },
            {
                "id": "memory:fraud-prod",
                "kind": "memory",
                "label": "Payments retry timeout escalation procedure",
                "props": {"scope": {"domain": "fraud", "stage": "prod"}},
            },
            {
                "id": "memory:unscoped",
                "kind": "memory",
                "label": "Payments retry timeout escalation procedure",
                "props": {},
            },
            {
                "id": "doc:prod-runbook",
                "kind": "doc",
                "label": "Payments production retry runbook evidence",
                "props": {},
            },
            {
                "record_type": "edge",
                "id": "documents:prod-runbook",
                "src_id": "memory:payments-prod",
                "dst_id": "doc:prod-runbook",
                "rel_type": "SUPPORTED_BY",
            },
            {
                "record_type": "edge",
                "id": "related:staging",
                "src_id": "memory:payments-prod",
                "dst_id": "memory:payments-stage",
                "rel_type": "RELATED_TO",
            },
        ],
        namespace="demo",
    )
    return store


def test_scope_keeps_only_exactly_matching_memory_and_preserves_other_nodes(tmp_path):
    store = scoped_store(tmp_path / "scope.db")
    task = "payments retry timeout escalation procedure"
    all_context = build_context(
        store, namespace="demo", task=task, max_depth=1, limit=20
    )
    scoped = build_context(
        store,
        namespace="demo",
        task=task,
        max_depth=1,
        limit=20,
        memory_scope={"domain": "payments", "stage": "prod"},
    )
    all_ids = {row["node"]["id"] for row in all_context["nodes"]}
    scoped_ids = {row["node"]["id"] for row in scoped["nodes"]}
    assert {
        "memory:payments-prod",
        "memory:payments-stage",
        "memory:fraud-prod",
    } <= all_ids
    assert "memory:payments-prod" in scoped_ids
    assert "doc:prod-runbook" in scoped_ids
    assert not scoped_ids & {
        "memory:payments-stage",
        "memory:fraud-prod",
        "memory:unscoped",
    }
    assert scoped["memory_scope"] == {"domain": "payments", "stage": "prod"}
    assert all(
        edge["src_id"] != "memory:payments-stage"
        and edge["dst_id"] != "memory:payments-stage"
        for edge in scoped["edges"]
    )


def test_scope_applies_to_explicit_memory_start_node(tmp_path):
    store = scoped_store(tmp_path / "start.db")
    with pytest.raises(ValueError, match="no context seeds match"):
        build_context(
            store,
            namespace="demo",
            task="",
            start_id="memory:payments-stage",
            memory_scope={"domain": "payments", "stage": "prod"},
        )


def test_fts_scope_filter_runs_before_limit(tmp_path):
    store = GraphStore(tmp_path / "fts-limit.db")
    store.init_schema()
    records = [
        {
            "id": f"memory:staging-{index:02d}",
            "kind": "memory",
            "label": "payment retry escalation policy",
            "props": {"scope": {"environment": "staging"}},
        }
        for index in range(24)
    ]
    records.append(
        {
            "id": "memory:production",
            "kind": "memory",
            "label": "payment retry escalation policy",
            "props": {"scope": {"environment": "production"}},
        }
    )
    ingest_batch(store, records, namespace="demo")

    hits = store.search_fts(
        "demo",
        "payment retry escalation policy",
        limit=1,
        memory_scope={"environment": "production"},
    )

    assert [hit["node"]["id"] for hit in hits] == ["memory:production"]


@pytest.mark.parametrize(
    "scope",
    [
        {},
        {"domain": ""},
        {"bad-key": "prod"},
        {"domain": 4},
        {1: "prod"},
        [],
    ],
)
def test_invalid_memory_scope_is_rejected(tmp_path, scope):
    store = scoped_store(tmp_path / "invalid.db")
    with pytest.raises(ValueError, match="memory_scope"):
        build_context(store, namespace="demo", task="payments", memory_scope=scope)


def test_cli_accepts_memory_scope_json(tmp_path, capsys):
    db = tmp_path / "cli.db"
    scoped_store(db)
    status = main(
        [
            "context",
            "--db",
            str(db),
            "--namespace",
            "demo",
            "--task",
            "payments retry timeout",
            "--memory-scope",
            '{"domain":"payments","stage":"prod"}',
        ]
    )
    assert status == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["memory_scope"] == {"domain": "payments", "stage": "prod"}
    assert "memory:payments-stage" not in {
        row["node"]["id"] for row in payload["nodes"]
    }


def test_cli_rejects_invalid_memory_scope_json(tmp_path, capsys):
    db = tmp_path / "cli-invalid.db"
    scoped_store(db)
    status = main(
        [
            "context",
            "--db",
            str(db),
            "--namespace",
            "demo",
            "--task",
            "payments retry timeout",
            "--memory-scope",
            "{invalid",
        ]
    )
    assert status == 2
    assert "memory_scope must be a JSON object" in capsys.readouterr().err


def test_http_context_accepts_url_encoded_memory_scope(tmp_path):
    import threading
    import time
    import urllib.request

    store = scoped_store(tmp_path / "http.db")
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
    scope = quote(
        json.dumps({"domain": "payments", "stage": "prod"}, separators=(",", ":"))
    )
    url = f"http://127.0.0.1:{port}/v1/context?task=payments+retry&memory_scope={scope}"
    with urllib.request.urlopen(url, timeout=3) as response:
        payload = json.loads(response.read())
    assert payload["memory_scope"] == {"domain": "payments", "stage": "prod"}
    assert "memory:payments-stage" not in {
        row["node"]["id"] for row in payload["nodes"]
    }
    from urllib.error import HTTPError

    with pytest.raises(HTTPError) as error:
        urllib.request.urlopen(
            f"http://127.0.0.1:{port}/v1/context?task=payments&memory_scope=%7Binvalid",
            timeout=3,
        )
    assert error.value.code == 400
