# Changelog

## [Unreleased]

- 2027-01-02: Add opt-in recoverable context budgets. CLI, HTTP, and MCP can return omitted node IDs inside the exact byte cap so clients can fetch full nodes on demand.
- 2027-01-02: Stop simple-path enumeration after the 48-path response cap, while preserving the complete reachable node and edge result. Add dense-graph regression coverage.
- 2027-01-02: Add opt-in task-specific memory feedback ranking across CLI, HTTP context reads, and MCP. Store namespace-scoped ratings locally, preserve them in portable bundle v4, reject feedback on historical retrieval, and reject ratings for non-memory nodes.
- 2027-01-01: Keep safely parsed literal import edges when another part of a JavaScript or TypeScript file has a syntax error. The scan still reports incomplete analysis.
- Follow ordered arrays of tracked repo-local TypeScript base configs. Later configs override earlier `paths` and `baseUrl` values.
- Follow safe repo-local relative TypeScript config inheritance so test-impact graphs resolve aliases from tracked base configs. Keep package, outside-repository, untracked, cyclic, and invalid inheritance marked incomplete.
- 2027-01-01: Resolve literal JavaScript/TypeScript imports through local `tsconfig` path aliases, report unsupported config inheritance as incomplete, and separate known asset imports from unresolved source imports.
- 2027-01-01: Add optional JavaScript/TypeScript module graphs and use local ES import paths to find likely web tests in `acg test-impact`; report parser gaps and keep the full-suite recommendation.
- Restrict test-impact filename matches to Python tests outside common production source directories, so docs and source modules are not reported as tests.
- Include a static symbol and relationship path for graph-linked test candidates.
- Map files under a leading `src/` directory to their importable Python package names.
- Add `acg test-impact` to prioritize likely tests from local Python call/import relationships and test-path conventions; keep the full-suite warning because static links are incomplete.
- Resolve absolute imports from nested packages against the repository module root in the Python source graph.
- 2026-12-30: Label source-scan graph edges as extracted declarations/imports or inferred static call targets.
- Add temporal relationship validity and revision history, including point-in-time traversal and bundle v3 preservation.
- Correct temporal `as-of` version selection at update boundaries and after the latest revision.
- Remove all hosted GitHub Actions workflows. Keep test, benchmark, package, and portfolio checks available as local commands.
- Add a bounded, offline Python source-flow audit with explicit source and sink rules.
- Add deterministic Python source scanning with provenance, import/definition edges, and conservative call resolution.
- Add an optional deterministic byte budget to context retrieval across Python, CLI, HTTP, and MCP.
- Enforce the context byte budget in serialized CLI, HTTP, and MCP responses.
- Add an offline context-budget benchmark for gold-evidence recall versus serialized bytes.
- **Scoped experience memory** — `acg context`, HTTP `/v1/context`, and MCP `contextgraph_context` can filter memory nodes by an exact `props.scope` object. Unscoped memory is excluded only when this opt-in filter is set.
- **Exact memory deduplication** — optional context output filtering removes repeated isolated memory nodes while preserving graph-linked nodes; the temporal-noise benchmark measures the change in distractor slots.

## [0.3.122] — 2026-12-22

Tag workflow verify (`v*` arg, `--wait`); `hub_release_sync.sh` one-shot — [RELEASE_v0.3.122.md](docs/RELEASE_v0.3.122.md).

## [0.3.121] — 2026-12-22

Portfolio hub companion version sync script; publish ↔ `build_wheel_smoke` parity test — [RELEASE_v0.3.121.md](docs/RELEASE_v0.3.121.md).

## [0.3.120] — 2026-12-22

MCP recall-check pytest parity; `acg recall-report --check` on publish wheel install — [RELEASE_v0.3.120.md](docs/RELEASE_v0.3.120.md).

## [0.3.119] — 2026-12-22

Sync wheel `published_benchmarks` on all metrics refresh paths; gate in Phase F+ acceptance — [RELEASE_v0.3.119.md](docs/RELEASE_v0.3.119.md).

## [0.3.118] — 2026-12-22

Package `published_benchmarks/*` in wheel for `acg recall-report` after pip install — [RELEASE_v0.3.118.md](docs/RELEASE_v0.3.118.md).

## [0.3.117] — 2026-12-22

Tag checklist prefetches Phase F+ acceptance; PLAN/EMBEDDINGS post-F+ ops — [RELEASE_v0.3.117.md](docs/RELEASE_v0.3.117.md).

## [0.3.116] — 2026-12-22

`scripts/phase_f_plus_acceptance.sh` bundles ROADMAP Q1–Q4 gates; recall ops documented in RELEASE_DISCIPLINE — [RELEASE_v0.3.116.md](docs/RELEASE_v0.3.116.md).

## [0.3.115] — 2026-12-22

`acg recall-report --check` wired into `ci_smoke.sh` and GitHub Actions `ci` — [RELEASE_v0.3.115.md](docs/RELEASE_v0.3.115.md).

## [0.3.114] — 2026-12-22

Recall gate HTTP `GET /v1/recall/check` + MCP `contextgraph_recall_check` — [RELEASE_v0.3.114.md](docs/RELEASE_v0.3.114.md).

## [0.3.113] — 2026-12-22

`acg recall-report --check` exits non-zero when recalls fall below baseline floors — [RELEASE_v0.3.113.md](docs/RELEASE_v0.3.113.md).

## [0.3.112] — 2026-12-22

`refresh_published_metrics.py` regenerates `RECALL_REPORT.md` and runs recall CI gate — [RELEASE_v0.3.112.md](docs/RELEASE_v0.3.112.md).

## [0.3.111] — 2026-12-22

`acg recall-report` CLI; `acg.recall_report` shared with eval publishers — [RELEASE_v0.3.111.md](docs/RELEASE_v0.3.111.md).

## [0.3.110] — 2026-12-22

GitHub Actions `ci` job runs Phase F+ `check_policy_ladder_presets` + `check_release_policy`; pytest guards `ci_smoke` ↔ workflow parity — [RELEASE_v0.3.110.md](docs/RELEASE_v0.3.110.md).

## [0.3.109] — 2026-12-22

Multi-tier published recall: pinned `RECALL_REPORT.md` + `check_published_recall_report.py` (baseline floors across default, scale, props) — [RELEASE_v0.3.109.md](docs/RELEASE_v0.3.109.md).

## [0.3.108] — 2026-12-22

Withdrawn tag (pointed at wrong commit); use **v0.3.109**.

## [0.3.107] — 2026-12-22

Q3 policy ladder factory: parse all 24 template `*-ladder` fixtures from JSONL (`unregistered_policy_ladders: 0`) — [RELEASE_v0.3.107.md](docs/RELEASE_v0.3.107.md).

## [0.3.106] — 2026-12-22

Phase F+ Q3 policy ladder factory + Q4 release discipline — [RELEASE_v0.3.106.md](docs/RELEASE_v0.3.106.md).

## [0.3.105] — 2026-12-22

Phase F+ primitives: need-graph evidence gate (CLI/HTTP/MCP) + `publish_recall_report.py`; strategy docs — [RELEASE_v0.3.105.md](docs/RELEASE_v0.3.105.md).

## [0.3.104] — 2026-12-22

Thirty-second default fixture `privileged-session-ladder`; 156-task discover portfolio — [RELEASE_v0.3.104.md](docs/RELEASE_v0.3.104.md).

## [0.3.103] — 2026-12-22

Scale `synthetic-hub-420`; 153-task discover portfolio — [RELEASE_v0.3.103.md](docs/RELEASE_v0.3.103.md).

## [0.3.102] — 2026-12-22

Thirty-first default fixture `immutable-backup-ladder`; 150-task discover portfolio — [RELEASE_v0.3.102.md](docs/RELEASE_v0.3.102.md).

## [0.3.101] — 2026-12-22

Scale `synthetic-hub-400`; 147-task discover portfolio — [RELEASE_v0.3.101.md](docs/RELEASE_v0.3.101.md).

## [0.3.100] — 2026-12-22

Thirtieth default fixture `audit-export-ladder`; 144-task discover portfolio — [RELEASE_v0.3.100.md](docs/RELEASE_v0.3.100.md).

## [0.3.99] — 2026-12-22

Scale `synthetic-hub-380`; 141-task discover portfolio — [RELEASE_v0.3.99.md](docs/RELEASE_v0.3.99.md).

## [0.3.98] — 2026-12-22

Twenty-ninth default fixture `sandbox-egress-ladder`; 138-task discover portfolio — [RELEASE_v0.3.98.md](docs/RELEASE_v0.3.98.md).

## [0.3.97] — 2026-12-22

Scale `synthetic-hub-360`; 135-task discover portfolio — [RELEASE_v0.3.97.md](docs/RELEASE_v0.3.97.md).

## [0.3.96] — 2026-12-22

Twenty-eighth default fixture `break-glass-ladder`; 132-task discover portfolio — [RELEASE_v0.3.96.md](docs/RELEASE_v0.3.96.md).

## [0.3.95] — 2026-12-22

Scale `synthetic-hub-340`; 129-task discover portfolio — [RELEASE_v0.3.95.md](docs/RELEASE_v0.3.95.md).

## [0.3.94] — 2026-12-22

Twenty-seventh default fixture `webhook-signing-ladder`; 126-task discover portfolio — [RELEASE_v0.3.94.md](docs/RELEASE_v0.3.94.md).

## [0.3.93] — 2026-12-22

Scale `synthetic-hub-320`; 123-task discover portfolio — [RELEASE_v0.3.93.md](docs/RELEASE_v0.3.93.md).

## [0.3.92] — 2026-12-22

Twenty-sixth default fixture `certificate-lifecycle-ladder`; 120-task discover portfolio — [RELEASE_v0.3.92.md](docs/RELEASE_v0.3.92.md).

## [0.3.91] — 2026-12-22

Scale `synthetic-hub-300`; 117-task discover portfolio — [RELEASE_v0.3.91.md](docs/RELEASE_v0.3.91.md).

## [0.3.90] — 2026-12-22

Twenty-fifth default fixture `finops-budget-ladder`; 114-task discover portfolio — [RELEASE_v0.3.90.md](docs/RELEASE_v0.3.90.md).

## [0.3.89] — 2026-12-22

Scale `synthetic-hub-280`; 111-task discover portfolio — [RELEASE_v0.3.89.md](docs/RELEASE_v0.3.89.md).

## [0.3.88] — 2026-12-22

Twenty-fourth default fixture `container-image-ladder`; 108-task discover portfolio — [RELEASE_v0.3.88.md](docs/RELEASE_v0.3.88.md).

## [0.3.87] — 2026-12-21

Scale `synthetic-hub-260`; 105-task discover portfolio — [RELEASE_v0.3.87.md](docs/RELEASE_v0.3.87.md).

## [0.3.86] — 2026-12-21

Twenty-third default fixture `network-segmentation-ladder`; 102-task discover portfolio — [RELEASE_v0.3.86.md](docs/RELEASE_v0.3.86.md).

## [0.3.85] — 2026-12-21

Scale `synthetic-hub-240`; 99-task discover portfolio — [RELEASE_v0.3.85.md](docs/RELEASE_v0.3.85.md).

## [0.3.84] — 2026-12-21

Twenty-second default fixture `encryption-key-ladder`; 96-task discover portfolio — [RELEASE_v0.3.84.md](docs/RELEASE_v0.3.84.md).

## [0.3.83] — 2026-12-21

Scale `synthetic-hub-220`; 93-task discover portfolio — [RELEASE_v0.3.83.md](docs/RELEASE_v0.3.83.md).

## [0.3.82] — 2026-12-21

Twenty-first default fixture `data-retention-ladder`; 90-task discover portfolio — [RELEASE_v0.3.82.md](docs/RELEASE_v0.3.82.md).

## [0.3.81] — 2026-12-21

Scale `synthetic-hub-200`; 87-task discover portfolio — [RELEASE_v0.3.81.md](docs/RELEASE_v0.3.81.md).

## [0.3.80] — 2026-12-21

Twentieth default fixture `identity-federation-ladder`; 84-task discover portfolio — [RELEASE_v0.3.80.md](docs/RELEASE_v0.3.80.md).

## [0.3.79] — 2026-12-21

Bench hybrid cases synced to policy cases — [RELEASE_v0.3.79.md](docs/RELEASE_v0.3.79.md).

## [0.3.78] — 2026-12-21

MCP bench hybrid context parity — [RELEASE_v0.3.78.md](docs/RELEASE_v0.3.78.md).

## [0.3.77] — 2026-12-21

Bench hybrid HTTP context + policy-case coverage — [RELEASE_v0.3.77.md](docs/RELEASE_v0.3.77.md).

## [0.3.76] — 2026-12-21

Parametrized bench policy temporal HTTP/MCP gates — [RELEASE_v0.3.76.md](docs/RELEASE_v0.3.76.md).

## [0.3.75] — 2026-12-21

Scale `synthetic-hub-180`; 81-task discover portfolio — [RELEASE_v0.3.75.md](docs/RELEASE_v0.3.75.md).

## [0.3.74] — 2026-12-21

Nineteenth default fixture `api-deprecation-ladder`; 78-task discover portfolio — [RELEASE_v0.3.74.md](docs/RELEASE_v0.3.74.md).

## [0.3.73] — 2026-12-21

HTTP `/v1/temporal-summary` + bench policy temporal-summary gates — [RELEASE_v0.3.73.md](docs/RELEASE_v0.3.73.md).

## [0.3.72] — 2026-12-21

HTTP/MCP history parity on bench policy fixture — [RELEASE_v0.3.72.md](docs/RELEASE_v0.3.72.md).

## [0.3.71] — 2026-12-21

props-supplied hybrid HTTP/MCP context parity on bench fixture — [RELEASE_v0.3.71.md](docs/RELEASE_v0.3.71.md).

## [0.3.70] — 2026-12-21

MCP as-of parity on bench policy fixture — [RELEASE_v0.3.70.md](docs/RELEASE_v0.3.70.md).

## [0.3.69] — 2026-12-21

HTTP `/v1/as-of` parity on bench policy fixture — [RELEASE_v0.3.69.md](docs/RELEASE_v0.3.69.md).

## [0.3.68] — 2026-12-21

Extend synthetic preset checker to `synthetic-hub-40` — [RELEASE_v0.3.68.md](docs/RELEASE_v0.3.68.md).

## [0.3.67] — 2026-12-21

Scale synthetic PRESETS ↔ manifest CI gate — [RELEASE_v0.3.67.md](docs/RELEASE_v0.3.67.md).

## [0.3.66] — 2026-12-21

Scale `synthetic-hub-160`; 75-task discover portfolio — [RELEASE_v0.3.66.md](docs/RELEASE_v0.3.66.md).

## [0.3.65] — 2026-12-21

Eighteenth default fixture `model-governance-ladder`; 72-task portfolio — [RELEASE_v0.3.65.md](docs/RELEASE_v0.3.65.md).

## [0.3.64] — 2026-12-21

Seventeenth default fixture `vendor-review-ladder`; 69-task discover portfolio — [RELEASE_v0.3.64.md](docs/RELEASE_v0.3.64.md).

## [0.3.63] — 2026-12-21

Expand policy temporal gate to all decision `need_graph` profiles — [RELEASE_v0.3.63.md](docs/RELEASE_v0.3.63.md).

## [0.3.62] — 2026-12-21

Ladder fixture `valid_from` + as-of eval gate in CI — [RELEASE_v0.3.62.md](docs/RELEASE_v0.3.62.md).

## [0.3.61] — 2026-12-21

Scale `synthetic-hub-140`; 66-task discover portfolio — [RELEASE_v0.3.61.md](docs/RELEASE_v0.3.61.md).

## [0.3.60] — 2026-12-21

Sixteenth default fixture `change-freeze-ladder`; 63-task discover portfolio — [RELEASE_v0.3.60.md](docs/RELEASE_v0.3.60.md).

## [0.3.59] — 2026-12-21

Fifteenth default fixture `secrets-rotation-ladder`; 60-task discover portfolio — [RELEASE_v0.3.59.md](docs/RELEASE_v0.3.59.md).

## [0.3.58] — 2026-12-21

Fourteenth default fixture `slo-burn-ladder`; 57-task discover portfolio — [RELEASE_v0.3.58.md](docs/RELEASE_v0.3.58.md).

## [0.3.57] — 2026-12-21

Thirteenth default fixture `dr-drill-ladder`; 54-task discover portfolio — [RELEASE_v0.3.57.md](docs/RELEASE_v0.3.57.md).

## [0.3.56] — 2026-12-21

Hub-120 portfolio namespace tests + README portfolio count parity — [RELEASE_v0.3.56.md](docs/RELEASE_v0.3.56.md).

## [0.3.55] — 2026-12-21

Scale `synthetic-hub-120`; 51-task portfolio; MCP.md parity test — [RELEASE_v0.3.55.md](docs/RELEASE_v0.3.55.md).

## [0.3.54] — 2026-12-21

Sixteenth fixture `privacy-audit-ladder`; 48-task portfolio; CI baselines tier checker — [RELEASE_v0.3.54.md](docs/RELEASE_v0.3.54.md).

## [0.3.53] — 2026-12-21

Eval spine `check_baselines_tiers.py` for all baseline manifests — [RELEASE_v0.3.53.md](docs/RELEASE_v0.3.53.md).

## [0.3.52] — 2026-12-21

Fifteenth fixture `supply-chain-ladder`; 45-task discover portfolio — [RELEASE_v0.3.52.md](docs/RELEASE_v0.3.52.md).

## [0.3.51] — 2026-12-21

Hybrid recall baseline pytest + MCP temporal summary parity — [RELEASE_v0.3.51.md](docs/RELEASE_v0.3.51.md).

## [0.3.50] — 2026-12-21

Props-tier `baselines_props.json` completes manifest baseline trilogy — [RELEASE_v0.3.50.md](docs/RELEASE_v0.3.50.md).

## [0.3.49] — 2026-12-21

Scale-tier `baselines_scale.json` + MCP ingest batch parity test — [RELEASE_v0.3.49.md](docs/RELEASE_v0.3.49.md).

## [0.3.48] — 2026-12-21

Fourteenth fixture `config-drift-ladder`; 42-task discover portfolio — [RELEASE_v0.3.48.md](docs/RELEASE_v0.3.48.md).

## [0.3.47] — 2026-12-21

Baselines.json aligned with nine default manifest fixtures — [RELEASE_v0.3.47.md](docs/RELEASE_v0.3.47.md).

## [0.3.46] — 2026-12-21

Golden fixture_need_graphs parity with discover profiles — [RELEASE_v0.3.46.md](docs/RELEASE_v0.3.46.md).

## [0.3.45] — 2026-12-21

Thirteenth fixture `access-audit-ladder`; 39-task discover portfolio — [RELEASE_v0.3.45.md](docs/RELEASE_v0.3.45.md).

## [0.3.44] — 2026-12-21

Discover need_graph refs must exist in fixture JSONL nodes — [RELEASE_v0.3.44.md](docs/RELEASE_v0.3.44.md).

## [0.3.43] — 2026-12-21

Manifest gold_ids must exist as fixture nodes — [RELEASE_v0.3.43.md](docs/RELEASE_v0.3.43.md).

## [0.3.42] — 2026-12-21

CI gate: strict-validate all manifest bench JSONL — [RELEASE_v0.3.42.md](docs/RELEASE_v0.3.42.md).

## [0.3.41] — 2026-12-21

MCP search/traverse/get_node parity pytest gates — [RELEASE_v0.3.41.md](docs/RELEASE_v0.3.41.md).

## [0.3.40] — 2026-12-21

Bundle import restores events and revisions for temporal DR — [RELEASE_v0.3.40.md](docs/RELEASE_v0.3.40.md).

## [0.3.39] — 2026-12-21

Twelfth bench `release-train`; 36-task discover portfolio; MCP `contextgraph_history` — [RELEASE_v0.3.39.md](docs/RELEASE_v0.3.39.md).

## [0.3.38] — 2026-12-21

HTTP `/v1/history` and `/v1/as-of` temporal parity with CLI — [RELEASE_v0.3.38.md](docs/RELEASE_v0.3.38.md).

## [0.3.37] — 2026-12-21

Eleventh fixture `synthetic-hub-80`; 33-task discover portfolio + scale published metrics — [RELEASE_v0.3.37.md](docs/RELEASE_v0.3.37.md).

## [0.3.36] — 2026-12-21

HTTP search/traverse parity, OpenAPI/README version gates, golden verify flags — [RELEASE_v0.3.36.md](docs/RELEASE_v0.3.36.md).

## [0.3.35] — 2026-12-21

TraceBench portfolio golden full JSON parity gate + HTTP `/v1/node` tests — [RELEASE_v0.3.35.md](docs/RELEASE_v0.3.35.md).

## [0.3.34] — 2026-12-21

Props discover profile `portfolio_namespace` isolation — [RELEASE_v0.3.34.md](docs/RELEASE_v0.3.34.md).

## [0.3.33] — 2026-12-21

Manifest ↔ discover bijection gate, min_recall spine parity, HTTP FTS fusion parity — [RELEASE_v0.3.33.md](docs/RELEASE_v0.3.33.md).

## [0.3.32] — 2026-12-21

Discover profiles gated on hybrid published_metrics tiers + props embedding_provider — [RELEASE_v0.3.32.md](docs/RELEASE_v0.3.32.md).

## [0.3.31] — 2026-12-21

CLI/HTTP fusion parity tests; discover profiles linked to published_metrics tiers — [RELEASE_v0.3.31.md](docs/RELEASE_v0.3.31.md).

## [0.3.30] — 2026-12-21

Scale `portfolio_namespace` profile gate, BENCH discover doc parity, props embedding discover test — [RELEASE_v0.3.30.md](docs/RELEASE_v0.3.30.md).

## [0.3.29] — 2026-12-21

30-task discover portfolio (scale hub-100); `check_discover_portfolio_profiles.py` manifest parity gate — [RELEASE_v0.3.29.md](docs/RELEASE_v0.3.29.md).

## [0.3.28] — 2026-12-21

27-task discover portfolio (scale `synthetic-hub-60`); `portfolio_namespace` for portfolio ingest isolation — [RELEASE_v0.3.28.md](docs/RELEASE_v0.3.28.md).

## [0.3.27] — 2026-12-21

24-task discover portfolio (+ props-supplied profile); `embedding_provider` in discover export — [RELEASE_v0.3.27.md](docs/RELEASE_v0.3.27.md).

## [0.3.26] — 2026-12-21

Published metrics scale tier metadata + sketch hybrid row manifest parity — [RELEASE_v0.3.26.md](docs/RELEASE_v0.3.26.md).

## [0.3.25] — 2026-12-21

Published metrics manifest parity (gold_count, min_recall); `ci_smoke` checker; refresh script self-validates — [RELEASE_v0.3.25.md](docs/RELEASE_v0.3.25.md).

## [0.3.24] — 2026-12-21

Published metrics fixture ids + task strings aligned with bench manifest; PRIMITIVES doc parity test — [RELEASE_v0.3.24.md](docs/RELEASE_v0.3.24.md).

## [0.3.23] — 2026-12-21

Temporal/primitives gates + stricter default `published_metrics.json` hybrid shape in `check_published_metrics_files` — [RELEASE_v0.3.23.md](docs/RELEASE_v0.3.23.md).

## [0.3.22] — 2026-12-21

HTTP `hybrid_embedding` query flag on `/v1/context`; OpenAPI + tests — [RELEASE_v0.3.22.md](docs/RELEASE_v0.3.22.md).

## [0.3.21] — 2026-12-21

Review-grade fusion contract tests (CLI + HTTP); stricter `check_published_metrics_files` hybrid key parity — [RELEASE_v0.3.21.md](docs/RELEASE_v0.3.21.md).

## [0.3.20] — 2026-12-21

Eval spine: `ci_smoke` props bench; fixed `diff_bench_reports` hybrid comparison; `check_published_metrics_files.py` in CI + `eval_spine_checks.sh`; [RELEASE_v0.3.20.md](docs/RELEASE_v0.3.20.md).

## [0.3.19] — 2026-12-21

`published_metrics_props.json` + `check_bench_report.py --include-props-embedding`; CI job `bench-props`; `refresh_published_metrics.py --include-props-embedding`.

## [0.3.18] — 2026-12-21

Optional **`props-supplied-v1`** bench tier: `auth-middleware-props-supplied` fixture; `acg bench --include-props-embedding`; `scripts/emit_props_supplied_sketch_fixture.py`.

## [0.3.17] — 2026-12-21

Eval spine: [EVAL_SPINE.md](docs/EVAL_SPINE.md), `eval_spine_checks.sh`, doc parity tests (`test_bench_md_parity`, `test_eval_spine_doc`); OpenAPI parse smoke test; post-0.3.16 maintainer docs (`gh_verify_tag_workflows`, BENCH CI section).

## [0.3.16] — 2026-12-21

ROADMAP maintenance table (phases AD–AM), `tag_release_checklist.sh`, PRIMITIVES CI gate pointer; tag exercises `portfolio-upstream` on `v*`.

## [0.3.15] — 2026-12-21

`acg bench --fts-only` skips hybrid embedding passes; `check_bench_report.py --fts-only` for matching local validation.

## [0.3.14] — 2026-12-21

`acg bench` JSON includes `all_fixtures_hybrid_embedding`; CI `check_bench_report.py` gates `fixtures_hybrid_embedding` recalls (and scale hybrid when `--include-scale`).

## [0.3.13] — 2026-12-21

`eval/check_bench_report.py` — CI and `ci_smoke.sh` compare `bench-ci-report.json` to `published_metrics.json` (Phase W).

## [0.3.12] — 2026-12-21

Ship `discover_profiles.json` in wheels; optional PyPI `publish` workflow + [docs/PUBLISHING.md](docs/PUBLISHING.md).

## [0.3.11] — 2026-12-21

Hub sync docs, forbidden naming CI gate, portfolio golden drift check (phases R–S). See [docs/RELEASE_v0.3.11.md](docs/RELEASE_v0.3.11.md).

## [0.3.8] — 2026-12-21

Scale tier benches, 21-task discover portfolio, seven default manifest fixtures.

## [0.3.0] — 2026-12-21

Initial public bench + TraceBench discover import (`acg-hash-v1` hybrid embeddings).

[Unreleased]: see [docs/ROADMAP.md](docs/ROADMAP.md) Phase T+.
