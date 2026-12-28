# ACG comprehensive roadmap (v0.1 → v0.3+)

This document is the **authoritative execution plan** for turning ACG from a v0.1 vertical slice into a review-grade, portfolio-integrated agent context graph. Phases are ordered by dependency; each phase ends with **verifiable acceptance checks**.

**Status legend:** `[ ]` planned · `[~]` in progress · `[x]` done

**Hosted workflow note:** Older phase entries below record the former GitHub Actions setup. The
workflows were removed on 2026-12-27. Current verification runs locally as described in [CI.md](CI.md).

## Current snapshot (**v0.3.122**)

| Area | Evidence |
|------|----------|
| Bench recall | **32** default fixtures (+ **19** scale + props tiers); FTS + hybrid JSON ↔ [`published_metrics.json`](../data/benchmarks/published_metrics.json); [`published_metrics_props.json`](../data/benchmarks/published_metrics_props.json) via local `acg bench --include-props-embedding` |
| Optional hybrid BYO | `props-supplied-v1` ([EMBEDDINGS.md](EMBEDDINGS.md)); bench fixture `auth-middleware-props-supplied` (`--include-props-embedding`); default `acg bench` uses `acg-hash-v1` |
| Discover portfolio | **156** tasks (52 fixtures); **1:1** bench manifest; profile checker + golden + local sibling parity checks |
| Primitives | Explicit fusion + MCP/HTTP query parity gated in pytest — [PRIMITIVES.md](PRIMITIVES.md) |
| Access | HTTP `/v1/{search,traverse,context,node,history,as-of,temporal-summary}` parity tests; OpenAPI version ↔ package ([QUERY.md](QUERY.md)) |
| Eval map | [EVAL_SPINE.md](EVAL_SPINE.md) · **197+** pytest ([local checks](CI.md)); `check_baselines_tiers.py` in the local eval spine; TraceBench golden JSON parity checked locally |
| Release ops | `tag_release_checklist.sh` · manual release and package steps ([PUBLISHING.md](PUBLISHING.md)) |

**Product focus (Phase F+):** eval spine is saturated — prioritize **runtime primitives and published metrics ops**, not manifest cardinality. See **Phase F+ — Strategy** below; fixture/scale additions are **frozen** unless they unlock a new primitive or close a measured recall gap.

---

## Design principles (non-negotiable)

1. **Local-first & deterministic** — same ingest + query → same JSON (modulo explicit timestamps in ingest metadata).
2. **Explicit relevance** — fused rankings return **decomposed scores** (FTS, graph depth, optional embedding), never opaque blending.
3. **Temporal honesty** — `as-of` reads use **revisions**, not “whatever row is latest.”
4. **Namespace isolation** — every API path carries `namespace`; no cross-tenant leakage in SQL.
5. **Apache-2.0** — no source-available engine forks; portable bundles over proprietary crawlers.
6. **Portfolio eval hooks** — TraceBench need-graph fixtures and KGA-style discover summaries are first-class artifacts.
7. **Operational realism** — WAL mode, busy timeouts, size limits, schema migrations, bundle round-trip.

---

## Additional robust enhancements (built into phases)

| Enhancement | Why | Phase |
|-------------|-----|-------|
| `acg_meta` + DB migration version | Safe schema upgrades in CI/user DBs | E |
| SQLite WAL + `busy_timeout` | Fewer “database is locked” flakes | E |
| `node_revisions` table | True historical `as-of` / audit | B |
| Prop-level JSON diff in events | Agents answer *what changed* | B |
| FTS5 `nodes_fts` synced on upsert | Production-ish search without external deps | A |
| `acg context` hybrid query | One agent entrypoint (search → seed → traverse) | A |
| Recall micro-bench (`tests/bench/`) | Gold-path metrics on sketch graph | A |
| JSON Schema per `NodeKind` | CI gate before ingest | C |
| Optional strict edge triples | Catch bad graphs early | C |
| `acg validate` + `--strict-edges` on ingest | Fail fast with line numbers | C |
| Checked-in TraceBench fixture | Repro eval without manual export | D |
| `eval/build_portfolio_discover_summary.py` | KGA/hub parity with other trends | D |
| Read-only HTTP API + `/health` | IDE/agents without MCP | E |
| `acg import-bundle` | Cold storage / DR round-trip | E |
| Docker Compose + volume | One-command demo | E |
| Ingest payload limits | DoS guard (max line / max props size) | C |
| MCP: `contextgraph_context`, temporal tools | Agent protocol completeness | A/B |

**Deferred (honest non-goals for now):** OpenCypher/Bolt, distributed LSM graph engine, managed ACG cloud, automatic ontology induction.

---

## Phase A — Query & retrieval `[x]`

**Goal:** Search and context assembly match user expectations of “agent graph memory.”

### Deliverables

- [x] FTS5 virtual table `nodes_fts` maintained on node upsert/delete
- [x] `acg search` with `fts_score`, `snippet`, `kind` filter
- [x] `acg context --task "..."` optional `--from`, `--depth`, `--rel-type`, weights documented ([QUERY.md](QUERY.md))
- [x] Ranking payload includes `scores: { fts, graph_proximity, combined }` per node
- [x] `tests/bench/test_sketch_recall.py` — recall@k on fixed labels/paths
- [x] MCP `contextgraph_context`

### Acceptance

```bash
pytest tests/bench -q
acg context --db … --namespace demo --task "payments auth" --depth 2
```

---

## Phase B — Temporal correctness `[x]`

### Deliverables

- [x] `node_revisions` on content-changing upserts
- [x] Events store `detail_json` with prop diffs where applicable
- [x] `acg history --id NODE`
- [x] `acg as-of --ts ISO --id NODE`
- [x] Validity: respect `valid_from` / `valid_to` when present
- [x] MCP `contextgraph_temporal_summary`, `contextgraph_as_of`
- [x] `tests/test_temporal.py`

---

## Phase C — Schema & ingest hardening `[x]`

### Deliverables

- [x] `schemas/node_kinds.json`, `schemas/edge_rules.json`
- [x] `acg validate path.jsonl [--strict-edges]`
- [x] Ingest `--strict-edges`, `--dry-run`, props/line limits
- [x] `tests/test_validate.py`, `tests/fixtures/bad_edge.jsonl`

---

## Phase D — Portfolio integration `[x]`

### Deliverables

- [x] `fixtures/tracebench/acg-auth-middleware-need-graph.json`
- [x] `eval/build_portfolio_discover_summary.py`
- [x] `docs/CURSOR_AGENT.md`

---

## Phase E — Access & operations `[x]`

### Deliverables

- [x] `acg_meta` migration runner (version 2)
- [x] `acg import-bundle --in DIR`
- [x] `acg serve` read-only HTTP
- [x] `docker-compose.yml` + `Dockerfile`
- [x] `docs/OPERATIONS.md`
- [x] `tests/test_bundle_roundtrip.py`

---

## Phase F — v0.3 visibility `[x]`

- [x] Published recall numbers in README + [BENCH.md](BENCH.md) (`acg bench`)
- [x] Optional embedding column + `--hybrid-embedding` (`acg-hash-v1`, explicit weights)
- [x] User-owned S3 sync script `scripts/sync_bundle_to_s3.py`
- [x] Hub `TREND_LEDGER.jsonl` row (github-portfolio)

---

## Execution log

| Date | Phase | Notes |
|------|-------|-------|
| 2026-12-21 | v0.1 | Initial ship (SQLite, traverse, LIKE search, MCP, TraceBench export sketch) |
| 2026-12-21 | A–E | v0.2.0: FTS, context, temporal revisions, validate, fixture, HTTP, Docker, bundle import |
| 2026-12-21 | F | v0.3.0: `acg bench`, hybrid embedding, S3 bundle sync, portfolio ledger |
| 2026-12-21 | G | TraceBench `acg-discover-import`, `acg export-discover`, smoke 19 |
| 2026-12-21 | H | HTTP bearer auth, decision-chain bench, openapi.yaml; KGA #185 + TraceBench RELAI docs |
| 2026-12-21 | I | `data/benchmarks/manifest.json`, CI `acg bench`, MCP hybrid_embedding |
| 2026-12-21 | I+ | `validate_discover_summary.py`, OpenAPI bearer; portfolio doc PRs (#62, …) |
| 2026-12-21 | I done | Provider registry + namespace isolation test; Phase F–I checklist complete |
| 2026-12-21 | J | service-mesh bench, baselines.json, TraceBench sketch golden test, KGA row builder |
| 2026-12-21 | J | Portfolio discover export (4 fixtures, 12 tasks, fixture_need_graphs) |
| 2026-12-21 | J→K | published_metrics.json gate; PRIMITIVES review checklist; Phase K upstream TraceBench |
| 2026-12-21 | K | TraceBench #152 + KGA #186 merged; incident-ladder 22-node bench |
| 2026-12-21 | K | 5-profile portfolio discover golden + TraceBench sketch sync |
| 2026-12-21 | L | data-platform-stress bench + per-fixture hybrid embedding published metrics |
| 2026-12-21 | M | 6-profile portfolio discover + CI bench artifact |
| 2026-12-21 | O | Deterministic synthetic bench generator (40-node hub fixture) |
| 2026-12-21 | P | Scale tier hub-60/100 + 21-task portfolio discover |
| 2026-12-21 | Q | Discover/manifest parity, scale published metrics, hub docs |
| 2026-12-21 | R | CI check_discover_portfolio_golden.py drift gate |
| 2026-12-21 | S | Hub sync docs, trend row helper, forbidden naming CI gate |
| 2026-12-21 | T | RELEASE_v0.3.11.md, CHANGELOG, GitHub tag v0.3.11 |
| 2026-12-21 | U | Tag-triggered CI, docs/CI.md, ci_smoke.sh; verified green main |
| 2026-12-21 | V | Packaged discover profiles + optional PyPI publish workflow |
| 2026-12-21 | W | check_bench_report.py ties CI artifacts to published_metrics |
| 2026-12-21 | X | v0.3.13 release + __version__ parity |
| 2026-12-21 | X | bench-scale CI job + --include-scale report checker |
| 2026-12-21 | Y | RELEASE_v0.3.13, GitHub release, hub index refresh, version pytest |
| 2026-12-21 | Z | diff_bench_reports.py for cross-tag artifact compare |
| 2026-12-21 | Z | publish workflow tag-triggered wheel dry-run + build_wheel_smoke.sh |
| 2026-12-21 | AA | all_fixtures_hybrid_embedding in bench JSON + CI checker (v0.3.14) |
| 2026-12-21 | AB | EMBEDDINGS.md / CI.md hybrid published-metrics gates |
| 2026-12-21 | AC | Hub index v0.3.14; tag v0.3.14 |
| 2026-12-21 | AD | acg bench --fts-only local fast path (v0.3.15) |
| 2026-12-21 | AE | RELEASE_v0.3.14.md |
| 2026-12-21 | AG | PORTFOLIO_UPSTREAM + check_portfolio_upstream.py |
| 2026-12-21 | AH | portfolio-upstream workflow_dispatch + --require-tracebench |
| 2026-12-21 | AI | KGA builder parity in check_portfolio_upstream + workflow |
| 2026-12-21 | AJ | RELEASE_v0.3.15.md |
| 2026-12-21 | AL | HUB_SYNC tagging playbook + print_hub_trend_row release URL |
| 2026-12-21 | AM | portfolio-upstream on v* tags |
| 2026-12-21 | AN | ROADMAP maintenance table AD–AM; tag_release_checklist.sh |
| 2026-12-21 | AO | v0.3.16 tag — ci + publish + portfolio-upstream all green |
| 2026-12-21 | AP | RELEASE_v0.3.16, PLAN/CI sync, pytest floor test |
| 2026-12-21 | AQ | BENCH.md CI parity docs; gh_verify_tag_workflows.sh |
| 2026-12-21 | AR | EVAL_SPINE.md + BENCH.md table parity test |
| 2026-12-21 | AS | eval spine doc path test + discover validator in index |
| 2026-12-21 | AT | openapi smoke test; eval_spine_checks.sh |
| 2026-12-21 | AU | v0.3.17 eval spine release tag |
| 2026-12-21 | AV | ROADMAP current snapshot + README version test |
| 2026-12-21 | AW | props-supplied bench tier + manifest fixture |
| 2026-12-21 | AX | published_metrics_props + bench-props CI gate |
| 2026-12-21 | AZ | ci_smoke bench-props parity; RELEASE_v0.3.19; BENCH props table test |
| 2026-12-21 | BA | diff_bench_reports hybrid fix; published_metrics JSON sanity in eval_spine |
| 2026-12-21 | BC | v0.3.20 — CI published_metrics check; bundle AZ+BA release |
| 2026-12-21 | BD | context fusion contract pytest; hybrid key parity in published_metrics checker |
| 2026-12-21 | BE | HTTP context fusion test; **v0.3.21** tag |
| 2026-12-21 | BF | HTTP hybrid_embedding query; **v0.3.22** tag |
| 2026-12-21 | BG | temporal as-of revision test; props tier in published_metrics checker |
| 2026-12-21 | BH | default published_metrics hybrid shape gate; **v0.3.23** tag |
| 2026-12-21 | BI | published_metrics fixture ids ↔ bench manifest tiers |
| 2026-12-21 | BJ | manifest task string parity; **v0.3.24** tag |
| 2026-12-21 | BK | gold_count + min_recall manifest parity; ci_smoke published_metrics gate |
| 2026-12-21 | BL | refresh_published_metrics self-check; **v0.3.25** tag |
| 2026-12-21 | BM | scale tier metadata + sketch_with_embedding manifest parity |
| 2026-12-21 | BN | **v0.3.26** tier snapshot metadata release |
| 2026-12-21 | BO | **24-task** discover portfolio + props `embedding_provider` in export |
| 2026-12-21 | BP | **v0.3.27** 24-task portfolio release |
| 2026-12-21 | BQ | **27-task** scale discover profile + `portfolio_namespace` ingest isolation |
| 2026-12-21 | BR | **v0.3.28** scale portfolio release |
| 2026-12-21 | BS | **30-task** portfolio (hub-100) + `check_discover_portfolio_profiles.py` |
| 2026-12-21 | BT | **v0.3.29** full scale tier discover release |
| 2026-12-21 | BU | Scale `portfolio_namespace` gate + BENCH.md discover parity + props embedding discover test |
| 2026-12-21 | BV | **v0.3.30** eval/doc hardening release |
| 2026-12-21 | BW | CLI/HTTP `build_context` parity tests; discover ↔ published_metrics profile gate |
| 2026-12-21 | BX | **v0.3.31** fusion + metrics linkage release |
| 2026-12-21 | BY | Discover ↔ hybrid published_metrics; MCP fusion parity; QUERY.md test |
| 2026-12-21 | BZ | **v0.3.32** hybrid metrics linkage release |
| 2026-12-21 | CA | Manifest ↔ discover bijection gate; HTTP FTS fusion parity; `min_recall` spine parity |
| 2026-12-21 | CB | **v0.3.33** portfolio-manifest closure release |
| 2026-12-21 | CC | Props discover `portfolio_namespace` (`demo-props-supplied`) isolation gate |
| 2026-12-21 | CD | **v0.3.34** props namespace release |
| 2026-12-21 | CE | TraceBench full JSON parity gate; HTTP `/v1/node` primitive test |
| 2026-12-21 | CF | **v0.3.35** upstream byte parity release |
| 2026-12-21 | CG | HTTP search/traverse parity; OpenAPI/README version gates |
| 2026-12-21 | CH | **v0.3.36** HTTP + doc parity release |
| 2026-12-21 | CJ | Scale `synthetic-hub-80` bench + discover profile → **33-task** portfolio |
| 2026-12-21 | CK | **v0.3.37** eleventh fixture release |
| 2026-12-21 | CL | HTTP `/v1/history` + `/v1/as-of` temporal parity |
| 2026-12-21 | CM | **v0.3.38** temporal HTTP release |
| 2026-12-21 | CN | Bench `release-train` + MCP `contextgraph_history` → **36-task** portfolio |
| 2026-12-21 | CO | **v0.3.39** twelfth fixture release |
| 2026-12-21 | CP | Bundle import restores events + revisions (temporal DR) |
| 2026-12-21 | CQ | **v0.3.40** bundle fidelity release |
| 2026-12-21 | CR | MCP search/traverse/get_node parity tests |
| 2026-12-21 | CS | **v0.3.41** MCP query parity release |
| 2026-12-21 | CT | Manifest fixture strict-validate CI gate |
| 2026-12-21 | CU | **v0.3.42** fixture validation release |
| 2026-12-21 | CV | Manifest `gold_ids` ⊆ fixture node ids gate |
| 2026-12-21 | CW | **v0.3.43** gold-id spine release |
| 2026-12-21 | CX | Discover need_graph refs ⊆ fixture nodes gate |
| 2026-12-21 | CY | **v0.3.44** portfolio graph-ref release |
| 2026-12-21 | CZ | Bench `access-audit-ladder` → **39-task** portfolio |
| 2026-12-21 | DA | **v0.3.45** thirteenth fixture release |
| 2026-12-21 | DB | Golden need_graph ↔ discover profiles parity gate |
| 2026-12-21 | DC | **v0.3.46** portfolio golden spine release |
| 2026-12-21 | DD | `baselines.json` ↔ default manifest bijection gate |
| 2026-12-21 | DE | **v0.3.47** baselines spine release |
| 2026-12-21 | DF | Bench `config-drift-ladder` → **42-task** portfolio |
| 2026-12-21 | DG | **v0.3.48** fourteenth fixture release |
| 2026-12-21 | DH | `baselines_scale.json` ↔ scale manifest; MCP ingest batch test |
| 2026-12-21 | DI | **v0.3.49** scale baselines release; hub sync |
| 2026-12-21 | DJ | `baselines_props.json` ↔ props manifest |
| 2026-12-21 | DK | **v0.3.50** props baselines release |
| 2026-12-21 | DL | Hybrid recall baselines pytest; MCP `temporal_summary` gate |
| 2026-12-21 | DM | **v0.3.51** hybrid baseline release |
| 2026-12-21 | DN | Bench `supply-chain-ladder` → **45-task** portfolio |
| 2026-12-21 | DO | **v0.3.52** fifteenth fixture release |
| 2026-12-21 | DP | `check_baselines_tiers.py` in eval spine |
| 2026-12-21 | DQ | **v0.3.53** baselines checker release |
| 2026-12-21 | DR | Bench `privacy-audit-ladder` → **48-task** portfolio |
| 2026-12-21 | DS | **v0.3.54** + CI `check_baselines_tiers` |
| 2026-12-21 | DT | Scale `synthetic-hub-120` → **51-task** portfolio; MCP.md parity test |
| 2026-12-21 | DU | **v0.3.55** scale ladder release |
| 2026-12-21 | DV | Hub-120 namespace pytest + README portfolio count gate |
| 2026-12-21 | DW | **v0.3.56** namespace/doc parity release |
| 2026-12-21 | DX | Bench `dr-drill-ladder` → **54-task** portfolio |
| 2026-12-21 | DY | **v0.3.57** DR drill fixture release |
| 2026-12-21 | DZ | Bench `slo-burn-ladder` → **57-task** portfolio |
| 2026-12-21 | EA | **v0.3.58** SLO burn fixture release |
| 2026-12-21 | EB | Bench `secrets-rotation-ladder` → **60-task** portfolio |
| 2026-12-21 | EC | **v0.3.59** secrets rotation fixture release |
| 2026-12-21 | ED | Bench `change-freeze-ladder` → **63-task** portfolio |
| 2026-12-21 | EE | **v0.3.60** change freeze fixture release |
| 2026-12-21 | EF | Scale `synthetic-hub-140` → **66-task** portfolio |
| 2026-12-21 | EG | **v0.3.61** scale hub-140 release |
| 2026-12-21 | EH | Ladder `valid_from` + as-of eval gate in CI |
| 2026-12-21 | EI | **v0.3.62** temporal primitive release |
| 2026-12-21 | EJ | Policy `valid_from` gate covers all decision start_id profiles |
| 2026-12-21 | EK | **v0.3.63** policy temporal expansion release |
| 2026-12-21 | EL | Bench `vendor-review-ladder` → **69-task** portfolio |
| 2026-12-21 | EM | **v0.3.64** vendor review fixture release |
| 2026-12-21 | EN | Bench `model-governance-ladder` → **72-task** portfolio |
| 2026-12-21 | EO | **v0.3.65** model governance fixture release |
| 2026-12-21 | EP | Scale `synthetic-hub-160` → **75-task** portfolio |
| 2026-12-21 | EQ | **v0.3.66** scale hub-160 release |
| 2026-12-21 | ER | Scale PRESETS ↔ manifest gate (`check_synthetic_scale_presets.py`) |
| 2026-12-21 | ES | **v0.3.67** scale generator parity release |
| 2026-12-21 | ET | `synthetic-hub-40` ↔ `hub-40` preset in scale checker |
| 2026-12-21 | EU | **v0.3.68** default synthetic preset parity release |
| 2026-12-21 | EV | HTTP `/v1/as-of` parity on bench policy fixture |
| 2026-12-21 | EW | **v0.3.69** HTTP bench temporal release |
| 2026-12-21 | EX | MCP as-of parity on bench policy fixture |
| 2026-12-21 | EY | **v0.3.70** MCP bench temporal release |
| 2026-12-21 | EZ | props-supplied hybrid context HTTP/MCP on bench fixture |
| 2026-12-21 | FA | **v0.3.71** BYO hybrid surface parity release |
| 2026-12-21 | FB | HTTP/MCP history parity on bench policy fixture |
| 2026-12-21 | FC | **v0.3.72** bench history temporal release |
| 2026-12-21 | FD | HTTP `/v1/temporal-summary` + bench policy summary gates |
| 2026-12-21 | FE | **v0.3.73** temporal-summary HTTP/MCP release |
| 2026-12-21 | FF | Bench `api-deprecation-ladder` → **78-task** portfolio |
| 2026-12-21 | FG | **v0.3.74** nineteenth default fixture release |
| 2026-12-21 | FH | Scale `synthetic-hub-180` → **81-task** portfolio |
| 2026-12-21 | FI | **v0.3.75** scale hub-180 release |
| 2026-12-21 | FJ | Parametrized bench policy temporal gates (2 ladders) |
| 2026-12-21 | FK | **v0.3.76** bench temporal matrix release |
| 2026-12-21 | FL | Bench hybrid HTTP + policy-case coverage pytest |
| 2026-12-21 | FM | **v0.3.77** hybrid bench context release |
| 2026-12-21 | FN | MCP bench hybrid context parity |
| 2026-12-21 | FO | **v0.3.78** MCP hybrid bench release |
| 2026-12-21 | FP | Bench hybrid cases synced to policy cases |
| 2026-12-21 | FQ | **v0.3.79** surface case sync release |
| 2026-12-21 | FR | Bench `identity-federation-ladder` → **84-task** portfolio |
| 2026-12-21 | FS | **v0.3.80** twentieth default fixture release |
| 2026-12-21 | FT | Scale `synthetic-hub-200` → **87-task** portfolio |
| 2026-12-21 | FU | **v0.3.81** scale hub-200 release |
| 2026-12-21 | FV | Bench `data-retention-ladder` → **90-task** portfolio |
| 2026-12-21 | FW | **v0.3.82** twenty-first default fixture release |
| 2026-12-21 | FX | Scale `synthetic-hub-220` → **93-task** portfolio |
| 2026-12-21 | FY | **v0.3.83** scale hub-220 release |
| 2026-12-21 | FZ | Bench `encryption-key-ladder` → **96-task** portfolio |
| 2026-12-21 | GA | **v0.3.84** twenty-second default fixture release |
| 2026-12-21 | GB | Scale `synthetic-hub-240` → **99-task** portfolio |
| 2026-12-21 | GC | **v0.3.85** scale hub-240 release |
| 2026-12-21 | GD | Bench `network-segmentation-ladder` → **102-task** portfolio |
| 2026-12-21 | GE | **v0.3.86** twenty-third default fixture release |
| 2026-12-21 | GF | Scale `synthetic-hub-260` → **105-task** portfolio |
| 2026-12-21 | GG | **v0.3.87** scale hub-260 release |
| 2026-12-22 | GH | Bench `container-image-ladder` → **108-task** portfolio |
| 2026-12-22 | GI | **v0.3.88** twenty-fourth default fixture release |
| 2026-12-22 | GJ | Scale `synthetic-hub-280` → **111-task** portfolio |
| 2026-12-22 | GK | **v0.3.89** scale hub-280 release |
| 2026-12-22 | GL | Bench `finops-budget-ladder` → **114-task** portfolio |
| 2026-12-22 | GM | **v0.3.90** twenty-fifth default fixture release |
| 2026-12-22 | GN | Scale `synthetic-hub-300` → **117-task** portfolio |
| 2026-12-22 | GO | **v0.3.91** scale hub-300 release |
| 2026-12-22 | GP | Bench `certificate-lifecycle-ladder` → **120-task** portfolio |
| 2026-12-22 | GQ | **v0.3.92** twenty-sixth default fixture release |
| 2026-12-22 | GR | Scale `synthetic-hub-320` → **123-task** portfolio |
| 2026-12-22 | GS | **v0.3.93** scale hub-320 release |
| 2026-12-22 | GT | Bench `webhook-signing-ladder` → **126-task** portfolio |
| 2026-12-22 | GU | **v0.3.94** twenty-seventh default fixture release |
| 2026-12-22 | GV | Scale `synthetic-hub-340` → **129-task** portfolio |
| 2026-12-22 | GW | **v0.3.95** scale hub-340 release |
| 2026-12-22 | GX | Bench `break-glass-ladder` → **132-task** portfolio |
| 2026-12-22 | GY | **v0.3.96** twenty-eighth default fixture release |
| 2026-12-22 | GZ | Scale `synthetic-hub-360` → **135-task** portfolio |
| 2026-12-22 | HA | **v0.3.97** scale hub-360 release |
| 2026-12-22 | HB | Bench `sandbox-egress-ladder` → **138-task** portfolio |
| 2026-12-22 | HC | **v0.3.98** twenty-ninth default fixture release |
| 2026-12-22 | HD | Scale `synthetic-hub-380` → **141-task** portfolio |
| 2026-12-22 | HE | **v0.3.99** scale hub-380 release |
| 2026-12-22 | HF | Bench `audit-export-ladder` → **144-task** portfolio |
| 2026-12-22 | HG | **v0.3.100** thirtieth default fixture release |
| 2026-12-22 | HH | Scale `synthetic-hub-400` → **147-task** portfolio |
| 2026-12-22 | HI | **v0.3.101** scale hub-400 release |
| 2026-12-22 | HJ | Bench `immutable-backup-ladder` → **150-task** portfolio |
| 2026-12-22 | HK | **v0.3.102** thirty-first default fixture release |
| 2026-12-22 | HL | Scale `synthetic-hub-420` → **153-task** portfolio |
| 2026-12-22 | HM | **v0.3.103** scale hub-420 release |
| 2026-12-22 | HN | Bench `privileged-session-ladder` → **156-task** portfolio |
| 2026-12-22 | HO | **v0.3.104** thirty-second default fixture release |
| 2026-12-22 | HP | Phase F+ Q1 need-graph evidence gate (CLI/HTTP/MCP) |
| 2026-12-22 | HQ | Phase F+ Q2 `publish_recall_report.py` + ci_smoke hook |
| 2026-12-22 | HR | Phase F+ Q3 policy ladder factory + preset checker |
| 2026-12-22 | HS | Phase F+ Q4 `release_policy.json` + expansion caps |
| 2026-12-22 | HT | **v0.3.106** Phase F+ ship (need-graph + factory + discipline) |
| 2026-12-22 | HU | Phase F+ Q3 — all 24 template policy ladders auto-parsed; factory gate green |
| 2026-12-22 | HV | **v0.3.107** Q3 completion release |
| 2026-12-22 | HW | Multi-tier `RECALL_REPORT.md` + baseline-aware recall gate |
| 2026-12-22 | HX | **v0.3.109** published recall ops release (supersedes mis-pointed `v0.3.108` tag) |
| 2026-12-22 | HY | GitHub `ci` workflow ↔ `ci_smoke` Phase F+ gates (policy ladder + release policy) |
| 2026-12-22 | HZ | **v0.3.110** CI parity release |
| 2026-12-22 | IA | `acg recall-report` CLI + `acg.recall_report` shared with eval scripts |
| 2026-12-22 | IB | **v0.3.111** recall CLI release |
| 2026-12-22 | IC | `refresh_published_metrics` ↔ `RECALL_REPORT.md` coupling |
| 2026-12-22 | ID | **v0.3.112** metrics refresh ops release |
| 2026-12-22 | IE | `acg recall-report --check` exit gate for pinned recalls |
| 2026-12-22 | IF | **v0.3.113** recall check gate release |
| 2026-12-22 | IG | HTTP `/v1/recall/check` + MCP `contextgraph_recall_check` parity |
| 2026-12-22 | IH | **v0.3.114** recall HTTP/MCP release |
| 2026-12-22 | II | `acg recall-report --check` in `ci_smoke` + GitHub `ci` |
| 2026-12-22 | IJ | **v0.3.115** recall CI gate release |
| 2026-12-22 | IK | `phase_f_plus_acceptance.sh` + Q2 recall ops in release discipline |
| 2026-12-22 | IL | **v0.3.116** Phase F+ acceptance ops release |
| 2026-12-22 | IM | Tag checklist runs `phase_f_plus_acceptance` before `ci_smoke`; PLAN post-F+ |
| 2026-12-22 | IN | **v0.3.117** release ops discipline |
| 2026-12-22 | IO | Wheel `published_benchmarks/*` for pip `acg recall-report` |
| 2026-12-22 | IP | **v0.3.118** packaged recall metrics release |
| 2026-12-22 | IQ | Wheel sync on metrics refresh (`--skip-recall-report`); F+ acceptance gate |
| 2026-12-22 | IR | **v0.3.119** wheel sync hygiene release |
| 2026-12-22 | IS | MCP `contextgraph_recall_check` pytest parity; publish wheel recall gate |
| 2026-12-22 | IT | **v0.3.120** recall MCP + wheel publish gate release |
| 2026-12-22 | IU | `sync_hub_companion_version.py` + publish/wheel smoke parity test |
| 2026-12-22 | IV | **v0.3.121** portfolio hub sync helper release |
| 2026-12-22 | IW | `gh_verify_tag_workflows.sh` tag arg + `--wait`; `hub_release_sync.sh` |
| 2026-12-22 | IX | **v0.3.122** tag verify + hub one-shot release |

## Phase G — TraceBench smoke `[x]`

- [x] `acg export-discover` portable summary (`schema_version` 1)
- [x] TraceBench `acg-discover-import` + `examples/acg/summary-sketch.json` ([#150](https://github.com/Rajkumar-Ravichandran/TraceBench/pull/150) merged)
- [x] Portfolio smoke **19** importers

## Phase H — Hardening `[x]`

- [x] `docs/openapi.yaml` for `acg serve`
- [x] Second bench fixture `examples/benchmark/decision-chain.jsonl`
- [x] HTTP auth token (`ACG_READ_TOKEN` / `--read-token`) for `acg serve`
- [x] Top-six doc parity (KGA #185; ds-decision / Alerts / gemma / Credit-Card / profile README)

## Phase I — Bench manifest & CI gates `[x]`

- [x] `data/benchmarks/manifest.json` (gold IDs, min recall)
- [x] `acg bench` + pytest manifest gate; CI runs `acg bench` + `export-discover`
- [x] MCP `contextgraph_context(hybrid_embedding=…)` aligned with CLI
- [x] Embedding provider registry (`acg providers`, `ACG_EMBEDDING_PROVIDER`, BYO via `props-supplied-v1`) — [EMBEDDINGS.md](EMBEDDINGS.md)

## Phase J — Continuous improvement `[x]`

- [x] Third bench fixture `multi-tenant` (namespace isolation in one DB)
- [x] `service-mesh` larger fixture + `data/benchmarks/baselines.json` regression gate
- [x] Portfolio hub companion row + profile README ACG spotlight
- [x] KGA `eval/build_acg_discover_summary.py` + `ACG_DISCOVER_CI.md` builder path
- [x] Golden TraceBench sketch parity (`fixtures/tracebench/summary-sketch-golden.json`, optional `tracebench` CLI gate)
- [x] Multi-fixture `export-discover --portfolio` + `data/discover/profiles.json` + golden `examples/discover/summary-portfolio.json`
- [x] `published_metrics.json` + pytest gate + `eval/refresh_published_metrics.py`
- [x] Review-grade primitive checklist in [PRIMITIVES.md](PRIMITIVES.md)

## Phase K — Portfolio upstream & scale `[x]`

- [x] TraceBench `examples/acg/summary-portfolio.json` ([#152](https://github.com/Rajkumar-Ravichandran/TraceBench/pull/152) merged)
- [x] `incident-ladder` fixture (22 nodes) in manifest + `published_metrics.json`
- [x] KGA `build_acg_discover_summary.py --portfolio` (post-#186 on KGA main)

- [x] Fifth discover profile (`incident-ladder`) + regenerated `summary-portfolio.json` (15 tasks)

## Phase L — Stress & hybrid regression `[x]`

- [x] TraceBench `summary-portfolio.json` synced (15 tasks; TraceBench `749a794`)
- [x] `data-platform-stress` (33 nodes) + `fixtures_hybrid_embedding` in `published_metrics.json` (schema v2)

## Phase M — Portfolio parity with bench scale `[x]`

- [x] Sixth discover profile (`data-platform-stress`) + **18-task** `summary-portfolio.json`
- [x] CI uploads `bench-ci-report.json` artifact on each run

## Phase N — Hub sync `[x]`

- [x] TraceBench `summary-portfolio.json` sync (18 tasks; TraceBench `c8924ec`)
- [x] Hub `TREND_LEDGER.jsonl` row (local github-portfolio)

## Phase O — Synthetic stress harness `[x]`

- [x] `synthetic_bench.py` + `scripts/generate_synthetic_bench.py` + `synthetic-hub-40` manifest fixture

## Phase P — Scale presets & portfolio parity `[x]`

- [x] `hub-60` / `hub-100` presets (`tier: scale`, `acg bench --include-scale`)
- [x] Seventh discover profile (`synthetic-hub-40`) + **21-task** portfolio golden

## Phase Q — Portfolio/bench alignment `[x]`

- [x] TraceBench portfolio sketch sync (21 tasks; TraceBench `0aeefd4`)
- [x] Discover profiles ≡ default manifest fixtures (`test_discover_manifest_align.py`)
- [x] `published_metrics_scale.json` + `refresh_published_metrics.py --include-scale`
- [x] Hub `EVAL_STACK.md` + `docs/PLAN.md` current-state pointers

## Phase R — Discover golden drift gate `[x]`

- [x] `eval/check_discover_portfolio_golden.py` in CI (portfolio summary must match generator)

## Phase S — Hub & naming policy `[x]`

- [x] `docs/HUB_SYNC.md` + `scripts/print_hub_trend_row.py`; portfolio index/ledger updated (v0.3.10+)
- [x] `eval/check_forbidden_naming.py` + `data/policy/forbidden_terms.txt` in CI

## Phase T — Release packaging `[x]`

- [x] `docs/RELEASE_v0.3.11.md` + root `CHANGELOG.md` + git tag `v0.3.11`

## Phase U — Release CI verification `[x]`

- [x] `main` CI green through `a9eccee` (36 tests + discover golden + naming policy)
- [x] CI on `v*` tags; `docs/CI.md` + `scripts/ci_smoke.sh` local parity

## Phase V — Distribution `[x]`

- [x] Wheel package-data (`discover_profiles.json`); `docs/PUBLISHING.md`
- [x] Optional `workflow_dispatch` [`.github/workflows/publish.yml`](../.github/workflows/publish.yml) (TestPyPI/PyPI secrets)

## Phase W — Bench CI vs published metrics `[x]`

- [x] `eval/check_bench_report.py` on `bench-ci-report.json` in CI + `ci_smoke.sh`

## Phase X — Release hygiene `[x]`

- [x] v0.3.13 tag after Phase W CI gate; `__version__` aligned with package version
- [x] `bench-scale` CI job on main/tags (`check_bench_report.py --include-scale`)

## Phase Y — Hub & GitHub release `[x]`

- [x] `docs/RELEASE_v0.3.13.md` + GitHub Release for tag `v0.3.13`
- [x] Portfolio hub `PORTFOLIO_INDEX.md` / `EVAL_STACK.md` → v0.3.13; trend ledger row
- [x] `test_version_parity.py` guards `acg.__version__` vs `pyproject.toml`

## Phase Z — Distribution verification `[x]`

- [x] `publish` workflow `v*` tag build job (`twine check` + wheel package-data pytest; upload optional via secrets)
- [x] `eval/diff_bench_reports.py` for comparing downloaded CI bench artifacts between tags
- [x] `scripts/build_wheel_smoke.sh` local parity with tag build job

## Phase AA — Hybrid embedding bench parity `[x]`

- [x] `acg bench` emits `all_fixtures_hybrid_embedding`; `check_bench_report.py` vs `fixtures_hybrid_embedding` (+ scale hybrid)

## Phase AB — Docs parity `[x]`

- [x] Hybrid embedding bench gates documented in `docs/EMBEDDINGS.md` + `docs/CI.md`

## Phase AC — Hub refresh `[x]`

- [x] Portfolio hub index/EVAL_STACK v0.3.14 hybrid bench gate (local `github-portfolio/`)

## Maintenance & portfolio ops (phases AD–AM) `[x]`

Consolidated release/maintenance spine after hybrid CI (AA–AB). Detail remains in the execution log above.

| Phase | Outcome |
|-------|---------|
| AD | `acg bench --fts-only` + `check_bench_report.py --fts-only` |
| AE | [RELEASE_v0.3.14.md](RELEASE_v0.3.14.md) |
| AF | [PUBLISHING.md](PUBLISHING.md) install pin → v0.3.15+ |
| AG | [PORTFOLIO_UPSTREAM.md](PORTFOLIO_UPSTREAM.md) + `check_portfolio_upstream.py` |
| AH | `portfolio-upstream` workflow (TraceBench `--require-tracebench`) |
| AI | KGA builder `--require-kga` in checker + workflow |
| AJ | [RELEASE_v0.3.15.md](RELEASE_v0.3.15.md) |
| AK | README → `PORTFOLIO_UPSTREAM.md` |
| AL | [HUB_SYNC.md](HUB_SYNC.md) tagging playbook; trend row → release URL |
| AM | `portfolio-upstream` on every `v*` tag push |

Post-tag helper: `./scripts/tag_release_checklist.sh` · Hub copy: [HUB_SYNC.md](HUB_SYNC.md).

## Phase AN — ROADMAP hygiene `[x]`

- [x] Collapse phases AD–AM into maintenance table (execution log preserved)

## Phase AO — Tag chain verification `[x]`

- [x] **v0.3.16** — `ci` + `publish` + `portfolio-upstream` green on tag push

## Phase AP — Docs & test floor `[x]`

- [x] `RELEASE_v0.3.16.md`; PLAN/CI/README synced; `test_pytest_floor.py` guards CI.md count

## Phase AQ — Bench docs & tag workflow helper `[x]`

- [x] BENCH.md CI gates (`check_bench_report`, scale job, diff script); `gh_verify_tag_workflows.sh`

## Phase AR — Eval spine index `[x]`

- [x] [EVAL_SPINE.md](EVAL_SPINE.md) one-page gate map; `test_bench_md_parity.py` vs `published_metrics`

## Phase AS — Eval spine integrity `[x]`

- [x] `test_eval_spine_doc.py` paths exist; EVAL_SPINE lists discover validators; CHANGELOG Unreleased

## Phase AT — API & fast eval checks `[x]`

- [x] `test_openapi.py`; `eval_spine_checks.sh` (naming + discover upstream without bench)

## Phase AU — Release `[x]`

- [x] **v0.3.17** — eval spine consolidation; triple tag workflows green

## Phase AV — Roadmap snapshot `[x]`

- [x] ROADMAP **Current snapshot (v0.3.17)** table; README ↔ `__version__` test

## Phase AW — props-supplied bench tier `[x]`

- [x] `auth-middleware-props-supplied` fixture (`tier: props_embedding`); `acg bench --include-props-embedding`; emit script

## Phase AX — props published metrics `[x]`

- [x] [`published_metrics_props.json`](../data/benchmarks/published_metrics_props.json); `check_bench_report.py --include-props-embedding`; CI `bench-props`; refresh flag

## Phase AZ — Local CI parity `[x]`

- [x] `ci_smoke.sh` runs props bench + `check_bench_report.py --include-props-embedding`
- [x] `RELEASE_v0.3.19.md`; BENCH.md props tier table + `test_bench_md_parity` / `test_ci_smoke_parity`

## Phase BA — Bench diff tooling `[x]`

- [x] `diff_bench_reports.py` compares `all_fixtures_hybrid_embedding.fixtures` (was no-op)
- [x] `eval/check_published_metrics_files.py` in `eval_spine_checks.sh`

## Phase BC — Release v0.3.20 `[x]`

- [x] `check_published_metrics_files.py` in GitHub **ci** job; **v0.3.20** tag + [RELEASE_v0.3.20.md](RELEASE_v0.3.20.md)

## Phase BD — Review-grade fusion contract `[x]`

- [x] `tests/test_context_fusion_contract.py` — `combined` equals weighted `scores`; hybrid keys parity in `check_published_metrics_files.py`

## Phase BE — Release v0.3.21 `[x]`

- [x] `tests/test_http_context_fusion.py`; **v0.3.21** tag + [RELEASE_v0.3.21.md](RELEASE_v0.3.21.md)

## Phase BF — HTTP hybrid embedding `[x]`

- [x] `/v1/context?hybrid_embedding=`; OpenAPI; **v0.3.22** + [RELEASE_v0.3.22.md](RELEASE_v0.3.22.md)

## Phase BG — Primitives hardening `[x]`

- [x] `test_as_of_payload_reads_revision_not_current_label`; props tier gates in `check_published_metrics_files`; MCP fusion import test

## Phase BH — Release v0.3.23 `[x]`

- [x] Require `fixtures_hybrid_embedding` + `sketch_with_embedding` on default published metrics; **v0.3.23** tag

## Phase BI — Manifest ↔ published metrics `[x]`

- [x] `check_published_metrics_files.py` fixture id sets match manifest tiers; `test_primitives_doc.py`

## Phase BJ — Release v0.3.24 `[x]`

- [x] Published metrics `task` strings ↔ manifest; **v0.3.24** tag

## Phase BK — Published metrics depth `[x]`

- [x] `gold_count` ↔ `len(gold_ids)`; `min_recall_at_gold` ↔ manifest; `ci_smoke.sh` runs `check_published_metrics_files`

## Phase BL — Maintainer refresh gate `[x]`

- [x] `refresh_published_metrics.py` invokes `check_published_metrics_files`; **v0.3.25** tag

## Phase BM — Tier snapshot metadata `[x]`

- [x] `published_metrics_scale.json` requires `tier: scale`; default `sketch_with_embedding` ↔ `auth-middleware` manifest row

## Phase BN — Release v0.3.26 `[x]`

- [x] Ship BM checker gates under **v0.3.26** tag

## Phase AY — Props discover profile `[x]`

- [x] Eighth profile `auth-middleware-props-supplied` → **24-task** portfolio golden; `embedding_provider` in discover export

## Phase BP — Release v0.3.27 `[x]`

- [x] Ship AY discover expansion under **v0.3.27** tag

## Phase BQ — Scale discover profile `[x]`

- [x] Ninth profile `synthetic-hub-60` (`portfolio_namespace`); **27-task** golden; `tests/test_discover_portfolio_namespace.py`

## Phase BR — Release v0.3.28 `[x]`

- [x] Ship BQ scale portfolio under **v0.3.28** tag

## Phase BS — Scale tier complete + profile gate `[x]`

- [x] Tenth profile `synthetic-hub-100`; **30-task** golden; `eval/check_discover_portfolio_profiles.py` in CI + `ci_smoke`

## Phase BT — Release v0.3.29 `[x]`

- [x] Ship BS under **v0.3.29** tag

## Phase BU — Eval/doc parity `[x]`

- [x] `check_discover_portfolio_profiles` scale `portfolio_namespace` rules; `test_bench_md_discover_parity`; `test_discover_props_embedding_task`

## Phase BV — Release v0.3.30 `[x]`

- [x] Ship BU under **v0.3.30** tag

## Phase BW — Fusion access parity `[x]`

- [x] `test_cli_context_fusion.py`; HTTP hybrid payload equals `build_context`; discover profiles ↔ published_metrics files in checker

## Phase BX — Release v0.3.31 `[x]`

- [x] Ship BW under **v0.3.31** tag

## Phase BY — Hybrid published metrics linkage `[x]`

- [x] Profile checker requires `fixtures_hybrid_embedding` rows + props `embedding_provider`; MCP/context doc parity tests

## Phase BZ — Release v0.3.32 `[x]`

- [x] Ship BY under **v0.3.32** tag

## Phase CA — Portfolio ↔ manifest closure `[x]`

- [x] Discover profiles cover every manifest fixture exactly once; `min_recall_at_gold` parity; HTTP FTS = `build_context`

## Phase CB — Release v0.3.33 `[x]`

- [x] Ship CA under **v0.3.33** tag

## Phase CC — Props portfolio namespace `[x]`

- [x] `auth-middleware-props-supplied` discover profile uses `demo-props-supplied`; checker requires props `portfolio_namespace`

## Phase CD — Release v0.3.34 `[x]`

- [x] Ship CC under **v0.3.34** tag

## Phase CE — Upstream golden parity `[x]`

- [x] `check_portfolio_upstream.py` requires TraceBench summary == ACG golden JSON; `test_http_node.py`

## Phase CF — Release v0.3.35 `[x]`

- [x] Ship CE under **v0.3.35** tag

## Phase CG — HTTP surface parity `[x]`

- [x] `test_http_search_traverse.py`; OpenAPI/README version parity; golden `acg_verified` gate

## Phase CH — Release v0.3.36 `[x]`

- [x] Ship CG under **v0.3.36** tag

## Phase CJ — Eleventh fixture (scale hub-80) `[x]`

- [x] `synthetic-hub-80` manifest + discover profile; `published_metrics_scale` + **33-task** golden

## Phase CK — Release v0.3.37 `[x]`

- [x] Ship CJ under **v0.3.37** tag

## Phase CL — Temporal HTTP parity `[x]`

- [x] `GET /v1/history` + `GET /v1/as-of` match CLI `history_payload` / `as_of_payload`; OpenAPI + QUERY.md

## Phase CM — Release v0.3.38 `[x]`

- [x] Ship CL under **v0.3.38** tag

## Phase CN — Twelfth fixture + MCP history `[x]`

- [x] `release-train` default-tier bench + discover profile; `contextgraph_history`; **36-task** golden

## Phase CO — Release v0.3.39 `[x]`

- [x] Ship CN under **v0.3.39** tag

## Phase CP — Bundle temporal restore `[x]`

- [x] `import-bundle` restores `events.jsonl` + `revisions.jsonl` via snapshot APIs; `test_bundle_preserves_temporal_ledger`

## Phase CQ — Release v0.3.40 `[x]`

- [x] Ship CP under **v0.3.40** tag

## Phase CR — MCP query parity `[x]`

- [x] `test_mcp_query_parity.py` for search / traverse / get_node JSON paths

## Phase CS — Release v0.3.41 `[x]`

- [x] Ship CR under **v0.3.41** tag

## Phase CT — Manifest JSONL validation gate `[x]`

- [x] `eval/check_manifest_fixtures_validate.py` in CI, `ci_smoke`, `eval_spine_checks`

## Phase CU — Release v0.3.42 `[x]`

- [x] Ship CT under **v0.3.42** tag

## Phase CV — Gold-id fixture gate `[x]`

- [x] `check_manifest_fixtures_validate` ensures manifest `gold_ids` exist as nodes in each JSONL

## Phase CW — Release v0.3.43 `[x]`

- [x] Ship CV under **v0.3.43** tag

## Phase CX — Discover need_graph refs `[x]`

- [x] `check_discover_portfolio_profiles` validates `start_id` + `required_evidence` ∈ fixture nodes; `node_ids_in_fixture_jsonl` in `acg.bench`

## Phase CY — Release v0.3.44 `[x]`

- [x] Ship CX under **v0.3.44** tag

## Phase CZ — Thirteenth fixture (access-audit-ladder) `[x]`

- [x] Default-tier IAM audit bench + discover profile; **39-task** golden + published_metrics

## Phase DA — Release v0.3.45 `[x]`

- [x] Ship CZ under **v0.3.45** tag

## Phase DB — Golden need_graph parity `[x]`

- [x] `check_discover_portfolio_profiles` matches golden `fixture_need_graphs` to profile `need_graph`; `acg_verified` on golden

## Phase DC — Release v0.3.46 `[x]`

- [x] Ship DB under **v0.3.46** tag

## Phase DD — Baselines manifest parity `[x]`

- [x] `baselines.json` covers all default-tier manifest fixtures; `tests/test_baselines_manifest.py`

## Phase DE — Release v0.3.47 `[x]`

- [x] Ship DD under **v0.3.47** tag

## Phase DF — Fourteenth fixture (config-drift-ladder) `[x]`

- [x] Default-tier config drift bench + discover profile; **42-task** golden + published_metrics

## Phase DG — Release v0.3.48 `[x]`

- [x] Ship DF under **v0.3.48** tag

## Phase DH — Scale baselines + MCP ingest gate `[x]`

- [x] `baselines_scale.json` for hub-60/80/100; `tests/test_baselines_scale_manifest.py`
- [x] `tests/test_mcp_ingest_batch.py` for `contextgraph_ingest_batch`

## Phase DI — Release v0.3.49 `[x]`

- [x] Ship DH under **v0.3.49** tag; local hub sync per [HUB_SYNC.md](HUB_SYNC.md)

## Phase DJ — Props baselines gate `[x]`

- [x] `baselines_props.json` for `auth-middleware-props-supplied`; manifest bijection + bench pytest

## Phase DK — Release v0.3.50 `[x]`

- [x] Ship DJ under **v0.3.50** tag

## Phase DL — Hybrid baselines + MCP temporal summary `[x]`

- [x] `tests/test_bench_baselines_hybrid.py` per tier; MCP `contextgraph_temporal_summary` in `test_mcp_temporal.py`

## Phase DM — Release v0.3.51 `[x]`

- [x] Ship DL under **v0.3.51** tag

## Phase DN — Fifteenth fixture (supply-chain-ladder) `[x]`

- [x] Default-tier supply chain / SBOM audit bench + discover profile; **45-task** golden + published_metrics

## Phase DO — Release v0.3.52 `[x]`

- [x] Ship DN under **v0.3.52** tag

## Phase DP — Baselines eval-spine checker `[x]`

- [x] `eval/check_baselines_tiers.py` + `eval_spine_checks.sh`; `tests/test_check_baselines_tiers.py`

## Phase DQ — Release v0.3.53 `[x]`

- [x] Ship DP under **v0.3.53** tag

## Phase DR — Sixteenth fixture (privacy-audit-ladder) `[x]`

- [x] Default-tier privacy / DSAR audit bench + discover profile; **48-task** golden + published_metrics

## Phase DS — Release v0.3.54 `[x]`

- [x] Ship DR under **v0.3.54** tag; `check_baselines_tiers.py` in CI + `ci_smoke`

## Phase DT — Scale hub-120 + MCP doc gate `[x]`

- [x] `synthetic-hub-120` scale bench + discover profile; manifest-driven scale metrics refresh; `test_mcp_md_parity.py`

## Phase DU — Release v0.3.55 `[x]`

- [x] Ship DT under **v0.3.55** tag

## Phase DV — Hub-120 namespace + README portfolio gate `[x]`

- [x] `test_discover_portfolio_namespace` covers hub-120; `test_readme_feature_map_portfolio.py`

## Phase DW — Release v0.3.56 `[x]`

- [x] Ship DV under **v0.3.56** tag

## Phase DX — DR drill default fixture `[x]`

- [x] `dr-drill-ladder` default-tier bench + discover profile; **54-task** golden

## Phase DY — Release v0.3.57 `[x]`

- [x] Ship DX under **v0.3.57** tag

## Phase DZ — SLO burn default fixture `[x]`

- [x] `slo-burn-ladder` default-tier bench + discover profile; **57-task** golden

## Phase EA — Release v0.3.58 `[x]`

- [x] Ship DZ under **v0.3.58** tag

## Phase EB — Secrets rotation default fixture `[x]`

- [x] `secrets-rotation-ladder` default-tier bench + discover profile; **60-task** golden

## Phase EC — Release v0.3.59 `[x]`

- [x] Ship EB under **v0.3.59** tag

## Phase ED — Change freeze default fixture `[x]`

- [x] `change-freeze-ladder` default-tier bench + discover profile; **63-task** golden

## Phase EE — Release v0.3.60 `[x]`

- [x] Ship ED under **v0.3.60** tag

## Phase EF — Scale hub-140 `[x]`

- [x] `synthetic-hub-140` scale bench + discover profile + `hub-140` preset; **66-task** golden

## Phase EG — Release v0.3.61 `[x]`

- [x] Ship EF under **v0.3.61** tag

## Phase EH — Ladder temporal eval gate `[x]`

- [x] `check_manifest_ladder_temporal.py` on all `*-ladder` fixtures (static + ingest as-of)

## Phase EI — Release v0.3.62 `[x]`

- [x] Ship EH under **v0.3.62** tag

## Phase EJ — Policy temporal gate expansion `[x]`

- [x] `check_manifest_policy_temporal.py` on all decision-policy discover profiles (bijection with discover cardinality)

## Phase EK — Release v0.3.63 `[x]`

- [x] Ship EJ under **v0.3.63** tag

## Phase EL — Vendor review default fixture `[x]`

- [x] `vendor-review-ladder` default-tier bench + discover profile; **69-task** golden

## Phase EM — Release v0.3.64 `[x]`

- [x] Ship EL under **v0.3.64** tag

## Phase EN — Model governance default fixture `[x]`

- [x] `model-governance-ladder` default-tier bench + discover profile; **72-task** golden

## Phase EO — Release v0.3.65 `[x]`

- [x] Ship EN under **v0.3.65** tag

## Phase EP — Scale hub-160 `[x]`

- [x] `synthetic-hub-160` scale bench + discover profile + `hub-160` preset; **75-task** golden

## Phase EQ — Release v0.3.66 `[x]`

- [x] Ship EP under **v0.3.66** tag

## Phase ER — Scale PRESETS manifest gate `[x]`

- [x] `check_synthetic_scale_presets.py` on `hub-60`…`hub-420` + JSONL generator parity

## Phase ES — Release v0.3.67 `[x]`

- [x] Ship ER under **v0.3.67** tag

## Phase ET — Default synthetic hub-40 gate `[x]`

- [x] `check_synthetic_scale_presets.py` covers `synthetic-hub-40` / `hub-40` JSONL parity

## Phase EU — Release v0.3.68 `[x]`

- [x] Ship ET under **v0.3.68** tag

## Phase EV — HTTP bench policy as-of `[x]`

- [x] `test_http_bench_policy_as_of.py` on `model-governance-ladder` policy `valid_from`

## Phase EW — Release v0.3.69 `[x]`

- [x] Ship EV under **v0.3.69** tag

## Phase EX — MCP bench policy as-of `[x]`

- [x] `test_mcp_bench_policy_as_of.py` on `model-governance-ladder`

## Phase EY — Release v0.3.70 `[x]`

- [x] Ship EX under **v0.3.70** tag

## Phase EZ — props-supplied hybrid surfaces `[x]`

- [x] HTTP/MCP hybrid `build_context` parity on `auth-middleware-props-supplied` with `props-supplied-v1`

## Phase FA — Release v0.3.71 `[x]`

- [x] Ship EZ under **v0.3.71** tag

## Phase FB — HTTP/MCP bench policy history `[x]`

- [x] `test_http_bench_policy_history.py` + `test_mcp_bench_policy_history.py` on `model-governance-ladder`

## Phase FC — Release v0.3.72 `[x]`

- [x] Ship FB under **v0.3.72** tag

## Phase FD — HTTP temporal-summary `[x]`

- [x] `GET /v1/temporal-summary` + `temporal_summary_payload`; bench policy HTTP/MCP summary tests

## Phase FE — Release v0.3.73 `[x]`

- [x] Ship FD under **v0.3.73** tag

## Phase FF — api-deprecation-ladder `[x]`

- [x] Nineteenth default-tier fixture + discover profile; **78-task** golden + TraceBench sync

## Phase FG — Release v0.3.74 `[x]`

- [x] Ship FF under **v0.3.74** tag

## Phase FH — Scale hub-180 `[x]`

- [x] `synthetic-hub-180` scale bench + discover profile + `hub-180` preset; **81-task** golden

## Phase FI — Release v0.3.75 `[x]`

- [x] Ship FH under **v0.3.75** tag

## Phase FJ — Bench policy temporal matrix `[x]`

- [x] `bench_policy_cases.py`; HTTP/MCP history/as-of/summary on model-governance + api-deprecation ladders

## Phase FK — Release v0.3.76 `[x]`

- [x] Ship FJ under **v0.3.76** tag

## Phase FL — Bench hybrid HTTP gate `[x]`

- [x] `test_http_bench_hybrid_context.py` + `test_bench_policy_cases_coverage.py`

## Phase FM — Release v0.3.77 `[x]`

- [x] Ship FL under **v0.3.77** tag

## Phase FN — MCP bench hybrid `[x]`

- [x] `test_mcp_bench_hybrid_context.py` + `bench_hybrid_cases.py`

## Phase FO — Release v0.3.78 `[x]`

- [x] Ship FN under **v0.3.78** tag

## Phase FP — Bench surface case sync `[x]`

- [x] `bench_hybrid_cases` derives from `bench_policy_cases`; `test_bench_surface_cases_sync.py`

## Phase FQ — Release v0.3.79 `[x]`

- [x] Ship FP under **v0.3.79** tag

## Phase FR — identity-federation-ladder `[x]`

- [x] Twentieth default-tier fixture + discover profile + bench surface cases; **84-task** golden

## Phase FS — Release v0.3.80 `[x]`

- [x] Ship FR under **v0.3.80** tag

## Phase FT — Scale hub-200 `[x]`

- [x] `synthetic-hub-200` scale bench + discover profile + `hub-200` preset; **87-task** golden

## Phase FU — Release v0.3.81 `[x]`

- [x] Ship FT under **v0.3.81** tag

## Phase FV — data-retention-ladder `[x]`

- [x] Twenty-first default-tier fixture + discover profile + bench surface cases; **90-task** golden

## Phase FW — Release v0.3.82 `[x]`

- [x] Ship FV under **v0.3.82** tag

## Phase FX — Scale hub-220 `[x]`

- [x] `synthetic-hub-220` scale bench + discover profile + `hub-220` preset; **93-task** golden

## Phase FY — Release v0.3.83 `[x]`

- [x] Ship FX under **v0.3.83** tag

## Phase FZ — encryption-key-ladder `[x]`

- [x] Twenty-second default-tier fixture + discover profile + bench surface cases; **96-task** golden

## Phase GA — Release v0.3.84 `[x]`

- [x] Ship FZ under **v0.3.84** tag

## Phase GB — Scale hub-240 `[x]`

- [x] `synthetic-hub-240` scale bench + discover profile + `hub-240` preset; **99-task** golden

## Phase GC — Release v0.3.85 `[x]`

- [x] Ship GB under **v0.3.85** tag

## Phase GD — network-segmentation-ladder `[x]`

- [x] Twenty-third default-tier fixture + discover profile + bench surface cases; **102-task** golden

## Phase GE — Release v0.3.86 `[x]`

- [x] Ship GD under **v0.3.86** tag

## Phase GF — Scale hub-260 `[x]`

- [x] `synthetic-hub-260` scale bench + discover profile + `hub-260` preset; **105-task** golden

## Phase GG — Release v0.3.87 `[x]`

- [x] Ship GF under **v0.3.87** tag

## Phase GH — container-image-ladder `[x]`

- [x] Twenty-fourth default-tier fixture + discover profile + bench surface cases; **108-task** golden

## Phase GI — Release v0.3.88 `[x]`

- [x] Ship GH under **v0.3.88** tag

## Phase GJ — Scale hub-280 `[x]`

- [x] `synthetic-hub-280` scale bench + discover profile + `hub-280` preset; **111-task** golden

## Phase GK — Release v0.3.89 `[x]`

- [x] Ship GJ under **v0.3.89** tag

## Phase GL — finops-budget-ladder `[x]`

- [x] Twenty-fifth default-tier fixture + discover profile + bench surface cases; **114-task** golden

## Phase GM — Release v0.3.90 `[x]`

- [x] Ship GL under **v0.3.90** tag

## Phase GN — Scale hub-300 `[x]`

- [x] `synthetic-hub-300` scale bench + discover profile + `hub-300` preset; **117-task** golden

## Phase GO — Release v0.3.91 `[x]`

- [x] Ship GN under **v0.3.91** tag

## Phase GP — certificate-lifecycle-ladder `[x]`

- [x] Twenty-sixth default-tier fixture + discover profile + bench surface cases; **120-task** golden

## Phase GQ — Release v0.3.92 `[x]`

- [x] Ship GP under **v0.3.92** tag

## Phase GR — Scale hub-320 `[x]`

- [x] `synthetic-hub-320` scale bench + discover profile + `hub-320` preset; **123-task** golden

## Phase GS — Release v0.3.93 `[x]`

- [x] Ship GR under **v0.3.93** tag

## Phase GT — webhook-signing-ladder `[x]`

- [x] Twenty-seventh default-tier fixture + discover profile + bench surface cases; **126-task** golden

## Phase GU — Release v0.3.94 `[x]`

- [x] Ship GT under **v0.3.94** tag

## Phase GV — Scale hub-340 `[x]`

- [x] `synthetic-hub-340` scale bench + discover profile + `hub-340` preset; **129-task** golden

## Phase GW — Release v0.3.95 `[x]`

- [x] Ship GV under **v0.3.95** tag

## Phase GX — break-glass-ladder `[x]`

- [x] Twenty-eighth default-tier fixture + discover profile + bench surface cases; **132-task** golden

## Phase GY — Release v0.3.96 `[x]`

- [x] Ship GX under **v0.3.96** tag

## Phase GZ — Scale hub-360 `[x]`

- [x] `synthetic-hub-360` scale bench + discover profile + `hub-360` preset; **135-task** golden

## Phase HA — Release v0.3.97 `[x]`

- [x] Ship GZ under **v0.3.97** tag

## Phase HB — sandbox-egress-ladder `[x]`

- [x] Twenty-ninth default-tier fixture + discover profile + bench surface cases; **138-task** golden

## Phase HC — Release v0.3.98 `[x]`

- [x] Ship HB under **v0.3.98** tag

## Phase HD — Scale hub-380 `[x]`

- [x] `synthetic-hub-380` scale bench + discover profile + `hub-380` preset; **141-task** golden

## Phase HE — Release v0.3.99 `[x]`

- [x] Ship HD under **v0.3.99** tag

## Phase HF — audit-export-ladder `[x]`

- [x] Thirtieth default-tier fixture + discover profile + bench surface cases; **144-task** golden

## Phase HG — Release v0.3.100 `[x]`

- [x] Ship HF under **v0.3.100** tag

## Phase HH — Scale hub-400 `[x]`

- [x] `synthetic-hub-400` scale bench + discover profile + `hub-400` preset; **147-task** golden

## Phase HI — Release v0.3.101 `[x]`

- [x] Ship HH under **v0.3.101** tag

## Phase HJ — immutable-backup-ladder `[x]`

- [x] Thirty-first default-tier fixture + discover profile + bench surface cases; **150-task** golden

## Phase HK — Release v0.3.102 `[x]`

- [x] Ship HJ under **v0.3.102** tag

## Phase HL — Scale hub-420 `[x]`

- [x] `synthetic-hub-420` scale bench + discover profile + `hub-420` preset; **153-task** golden

## Phase HM — Release v0.3.103 `[x]`

- [x] Ship HL under **v0.3.103** tag

## Phase HN — privileged-session-ladder `[x]`

- [x] Thirty-second default-tier fixture + discover profile + bench surface cases; **156-task** golden

## Phase HO — Release v0.3.104 `[x]`

- [x] Ship HN under **v0.3.104** tag

## Phase F+ — Strategy (eval-saturated → review-grade ops) `[x]`

Bench + discover portfolio already cover policy temporal gates, hybrid fusion, scale opt-in, and hub upstream parity. Further value is **operability and agent-facing gates**, not more copy-paste ladder JSONL.

| Track | Deliverable | Status |
|-------|-------------|--------|
| **Q1 Evidence gate** | `acg need-graph check`, `GET /v1/need-graph/check`, MCP `contextgraph_need_graph_check`; discover export uses same reachability helper | `[x]` |
| **Q2 Recall publication** | `acg recall-report` + pinned [`RECALL_REPORT.md`](../data/benchmarks/RECALL_REPORT.md); CLI/HTTP/MCP `--check` / `/v1/recall/check` / `contextgraph_recall_check` | `[x]` |
| **Q3 Ladder factory** | `acg.policy_ladder` (24 JSONL-derived presets) + generator + `check_policy_ladder_presets.py` (`unregistered_policy_ladders: 0`) | `[x]` |
| **Q4 Scale discipline** | `release_policy.json` + `check_release_policy.py` + [RELEASE_DISCIPLINE.md](RELEASE_DISCIPLINE.md) | `[x]` |

### Acceptance (Q1–Q2)

```bash
./scripts/phase_f_plus_acceptance.sh
```

## Phase AY+ — Continuous improvement `[ongoing]`

- [x] TraceBench `summary-portfolio.json` synced for CI `portfolio-upstream` (per release checklist)
- [x] Bench scale tier represented in discover portfolio (`synthetic-hub-60` + `synthetic-hub-100`)
- [x] Discover profiles bijection with full bench manifest (25/25 fixtures)
- [x] Scale ladder extended (`synthetic-hub-80`, `synthetic-hub-120`, `synthetic-hub-140`, `synthetic-hub-160`, `synthetic-hub-180`, `synthetic-hub-200`, `synthetic-hub-220`, `synthetic-hub-240`, `synthetic-hub-260`, `synthetic-hub-280`, `synthetic-hub-300`, `synthetic-hub-320`, `synthetic-hub-340`, `synthetic-hub-360`, `synthetic-hub-380`, `synthetic-hub-400`, `synthetic-hub-420`) in bench + discover
- [x] Temporal reads exposed on HTTP (review-grade primitive depth)
- [x] Default-tier `release-train` bench + portfolio eval expansion
- [x] Portable bundle restores temporal ledger (events + revisions)
- [x] MCP read tools parity-tested (search, traverse, get_node, history, as-of, context)
- [x] All manifest bench JSONL strict-validated in CI
- [x] Manifest `gold_ids` ⊆ fixture nodes (recall gate sanity)
- [x] Discover need_graph `start_id` / evidence ⊆ fixture nodes
- [x] Thirteenth fixture `access-audit-ladder` (IAM audit eval slice)
- [x] Golden `fixture_need_graphs` locked to discover profile `need_graph` fields
- [x] `baselines.json` 1:1 default-tier recall floors
- [x] Fourteenth fixture `config-drift-ladder` (config / feature-flag drift eval slice)
- [x] Fifteenth fixture `supply-chain-ladder` (SBOM / third-party audit eval slice)
- [x] Sixteenth fixture `privacy-audit-ladder` (DSAR / privacy audit eval slice)
- [x] `check_baselines_tiers.py` in GitHub Actions **ci** job + `ci_smoke.sh`
- [x] `baselines_scale.json` 1:1 scale-tier recall floors
- [x] MCP `ingest_batch` parity test
- [x] `baselines_props.json` 1:1 props_embedding-tier recall floors
- [x] Hybrid embedding recall gated by same `baselines*.json` floors (`test_bench_baselines_hybrid.py`)
- [x] MCP `contextgraph_temporal_summary` parity test
- [x] `check_baselines_tiers.py` gates all `baselines*.json` without pytest
- [x] Scale tier `synthetic-hub-120` + manifest-driven `refresh_published_metrics` scale ids
- [x] MCP.md tool ↔ pytest parity gate
- [x] Scale hub-120 `portfolio_namespace` isolation gated in pytest
- [x] README portfolio task/profile counts ↔ `discover_profiles.json`
- [x] Seventeenth manifest fixture / thirteenth default-tier `dr-drill-ladder` (resilience / DR eval slice)
- [x] Eighteenth manifest fixture / fourteenth default-tier `slo-burn-ladder` (SLO / error budget eval slice)
- [x] Nineteenth manifest fixture / fifteenth default-tier `secrets-rotation-ladder` (credential rotation eval slice)
- [x] Twentieth manifest fixture / sixteenth default-tier `change-freeze-ladder` (change management / freeze eval slice)
- [x] Ladder bench temporal honesty gate (`valid_from` + as-of on policy decisions)
- [x] Full decision-policy portfolio temporal gate (all decision `need_graph` profiles incl. release-train + scale hubs)
- [x] Twenty-first manifest fixture / seventeenth default-tier `vendor-review-ladder` (vendor security eval slice)
- [x] Twenty-second manifest fixture / eighteenth default-tier `model-governance-ladder` (ML governance eval slice)
- [x] Twenty-third manifest fixture / nineteenth default-tier `api-deprecation-ladder` (API sunset eval slice)
- [x] Twenty-fourth manifest fixture / twentieth default-tier `identity-federation-ladder` (IdP federation eval slice)
- [x] Thirtieth manifest fixture / twenty-first default-tier `data-retention-ladder` (PII retention eval slice)
- [x] Thirty-first manifest fixture / twenty-second default-tier `encryption-key-ladder` (KMS rotation eval slice)
- [x] Thirty-second manifest fixture / twenty-third default-tier `network-segmentation-ladder` (zero-trust segmentation eval slice)
- [x] Thirty-third manifest fixture / twenty-fourth default-tier `container-image-ladder` (container artifact eval slice)
- [x] Thirty-fourth manifest fixture / twenty-fifth default-tier `finops-budget-ladder` (cloud FinOps eval slice)
- [x] Thirty-fifth manifest fixture / twenty-sixth default-tier `certificate-lifecycle-ladder` (PKI TLS renewal eval slice)
- [x] Thirty-sixth manifest fixture / twenty-seventh default-tier `webhook-signing-ladder` (webhook HMAC signing eval slice)
- [x] Thirty-seventh manifest fixture / twenty-eighth default-tier `break-glass-ladder` (emergency break-glass access eval slice)
- [x] Thirty-eighth manifest fixture / twenty-ninth default-tier `sandbox-egress-ladder` (ML sandbox egress eval slice)
- [x] Thirty-ninth manifest fixture / thirtieth default-tier `audit-export-ladder` (regulated audit export eval slice)
- [x] Scale synthetic PRESETS ↔ manifest bijection + stale JSONL detector in CI
- [x] Default-tier `synthetic-hub-40` generator preset parity in same checker
- [x] HTTP `/v1/as-of` parity on ingested bench policy fixture (not sketch-only)
- [x] MCP as-of parity on same bench policy fixture (HTTP/MCP symmetry)
- [x] HTTP/MCP hybrid fusion on `props-supplied-v1` bench fixture (not sketch hash-only)
- [x] HTTP/MCP `/v1/history` on bench policy fixture (history + as-of symmetry on real JSONL)
- [x] HTTP `/v1/temporal-summary` parity with MCP; bench policy temporal trio on real JSONL
- [x] Parametrized bench policy HTTP/MCP temporal gates across multiple default ladders
- [x] HTTP hybrid `build_context` on default bench ladders (not sketch/props-only)
- [x] MCP hybrid context parity on same bench ladders (HTTP/MCP symmetry)
- [x] Single ladder list for bench policy temporal + hybrid pytest (`bench_policy_cases` → `bench_hybrid_cases`)
- [x] Runtime need-graph evidence gate (CLI/HTTP/MCP) shared with discover export
- [x] Published recall report script for hub/CI human readable metrics
- [x] Pinned multi-tier `RECALL_REPORT.md` + `check_published_recall_report.py`
- [x] GitHub Actions `ci` job parity with `ci_smoke` for Q3 policy ladder + Q4 release policy gates
- [x] `acg recall-report` agent-facing published metrics primitive (parity with `publish_recall_report.py`)
- [x] `refresh_published_metrics.py` rewrites `RECALL_REPORT.md` after metrics refresh
- [x] `acg recall-report --check` exit gate for sub-baseline pinned recalls
- [x] Recall gate HTTP `/v1/recall/check` + MCP `contextgraph_recall_check`
- [x] Packaged `published_benchmarks/*` in wheel for pip `acg recall-report`
- [x] Policy ladder generator (Q3) — all template `*-ladder` fixtures parsed into presets; generator round-trip gated in CI
- [x] Scale bump policy documented + enforced in release checklist (Q4)
- [x] MCP `contextgraph_recall_check` parity test (`tests/test_mcp_recall_check.py`)
- [x] Publish workflow + `build_wheel_smoke.sh` run `acg recall-report --check` on installed wheel
- [x] Portfolio hub companion version sync (`scripts/sync_hub_companion_version.py` + [HUB_SYNC.md](HUB_SYNC.md))
- [x] Hub one-shot release (`scripts/hub_release_sync.sh`); tag workflow verify accepts `v*` + `--wait`
