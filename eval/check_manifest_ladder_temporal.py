#!/usr/bin/env python3
"""Ladder bench fixtures: policy decisions must expose valid_from (temporal honesty)."""

from __future__ import annotations

import json
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from acg.bench import fixture_jsonl_path, load_manifest  # noqa: E402
from acg.ingest import ingest_jsonl  # noqa: E402
from acg.store import GraphStore  # noqa: E402

PROFILES_PATH = ROOT / "data" / "discover" / "profiles.json"


def _decision_valid_from_by_id(jsonl_path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in jsonl_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        row = json.loads(line)
        if row.get("record_type") != "node":
            continue
        vf = row.get("valid_from")
        if isinstance(vf, str) and vf:
            out[str(row["id"])] = vf
    return out


def _profiles_by_fixture() -> dict[str, dict]:
    doc = json.loads(PROFILES_PATH.read_text(encoding="utf-8"))
    return {p["fixture_id"]: p for p in doc.get("profiles", [])}


def _instant_before(iso_ts: str) -> str:
    normalized = iso_ts.replace("Z", "+00:00")
    dt = datetime.fromisoformat(normalized)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    before = dt - timedelta(seconds=1)
    return before.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main() -> int:
    manifest = load_manifest()
    profiles = _profiles_by_fixture()
    errors: list[str] = []
    checked: list[str] = []
    for fixture in manifest.get("fixtures", []):
        fid = fixture.get("id")
        if not isinstance(fid, str) or not fid.endswith("-ladder"):
            continue
        path = fixture_jsonl_path(fixture, ROOT)
        if not path.is_file():
            errors.append(f"{fid}: missing JSONL")
            continue
        valid_from = _decision_valid_from_by_id(path)
        prof = profiles.get(fid)
        if not prof:
            errors.append(f"{fid}: no discover profile")
            continue
        need = prof.get("need_graph") or {}
        start_id = need.get("start_id")
        if not isinstance(start_id, str):
            errors.append(f"{fid}: need_graph.start_id missing")
            continue
        vf = valid_from.get(start_id)
        if not vf:
            errors.append(f"{fid}: start_id {start_id!r} missing valid_from in JSONL")
            continue
        gold = fixture.get("gold_ids") or []
        if start_id not in gold:
            errors.append(f"{fid}: need_graph.start_id {start_id!r} not in manifest gold_ids")
        checked.append(fid)
        db = Path(tempfile.mkdtemp()) / "ladder-temporal.db"
        store = GraphStore(db)
        store.init_schema()
        ingest_jsonl(
            store,
            path,
            namespace=str(fixture["namespace"]),
            strict_edges=True,
            per_line_namespace=bool(fixture.get("multi_namespace")),
        )
        before_ts = _instant_before(vf)
        if store.get_node_as_of(str(fixture["namespace"]), start_id, before_ts) is not None:
            errors.append(f"{fid}: as-of before valid_from should be absent for {start_id!r}")
        if store.get_node_as_of(str(fixture["namespace"]), start_id, vf) is None:
            errors.append(f"{fid}: as-of at valid_from should return node for {start_id!r}")

    if errors:
        print(json.dumps({"status": "error", "errors": errors, "checked": checked}), file=sys.stderr)
        return 1
    print(json.dumps({"status": "ok", "ladder_fixtures_checked": len(checked), "fixture_ids": checked}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())