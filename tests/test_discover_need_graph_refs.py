from __future__ import annotations

import importlib.util
import json
from pathlib import Path

from acg.bench import load_manifest, node_ids_in_fixture_jsonl
from acg.discover_profiles import fixture_for_profile, load_discover_profiles

ROOT = Path(__file__).resolve().parents[1]


def _profiles_checker():
    path = ROOT / "eval" / "check_discover_portfolio_profiles.py"
    spec = importlib.util.spec_from_file_location("check_discover_portfolio_profiles", path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_all_profiles_need_graph_start_and_evidence_in_fixture_nodes() -> None:
    manifest = load_manifest()
    for profile in load_discover_profiles()["profiles"]:
        fid = profile["fixture_id"]
        fixture = fixture_for_profile(manifest, fid)
        node_ids = node_ids_in_fixture_jsonl(ROOT / fixture["path"])
        need = profile.get("need_graph")
        assert isinstance(need, dict), fid
        assert need["start_id"] in node_ids, fid
        for ev in need["required_evidence"]:
            assert ev in node_ids, (fid, ev)


def test_profiles_checker_errors_on_bad_need_graph_start_id(
    tmp_path: Path, monkeypatch
) -> None:
    checker = _profiles_checker()
    golden = json.loads(
        (ROOT / "examples" / "discover" / "summary-portfolio.json").read_text(encoding="utf-8")
    )
    golden_path = tmp_path / "summary-portfolio.json"
    golden_path.write_text(json.dumps(golden, indent=2) + "\n", encoding="utf-8")
    profiles_doc = json.loads((ROOT / "data/discover/profiles.json").read_text(encoding="utf-8"))
    profiles_doc["profiles"][0]["need_graph"]["start_id"] = "node:definitely-missing"
    profiles_path = tmp_path / "profiles.json"
    profiles_path.write_text(json.dumps(profiles_doc, indent=2) + "\n", encoding="utf-8")
    monkeypatch.setattr(checker, "GOLDEN", golden_path)
    monkeypatch.setattr(checker, "load_discover_profiles", lambda: profiles_doc)
    assert checker.main() == 1