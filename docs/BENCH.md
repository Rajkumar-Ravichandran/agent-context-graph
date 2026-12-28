# Local benchmarks

## Context budget recall sweep

`acg bench-context-budget` evaluates deterministic FTS and graph retrieval at several UTF-8
context byte limits. The default limits are 512, 1024, 2048, and 4096 bytes. Use
`--budgets 1024,2048,4096` to set a different comma-separated list. Use `--include-scale` to add
the scale-tier fixtures.

The JSON report includes macro-average recall against each fixture's gold evidence IDs, per-fixture
hits and misses, actual serialized bytes, and node counts. The command makes no model or network
calls. It measures retrieval coverage only. It does not measure generated answer quality, token
counts, production latency, or performance on real repositories. The fixtures are synthetic.
This is an exploratory comparison and does not change the pinned benchmark floors.

This sweep answers a different question from nearby tools. Context Mode's benchmark measures
output reduction and runtime. Its replay notes that it does not measure answer quality. Agent
Memory Benchmark also measures generated-answer accuracy, speed, and token cost, with a separate
retrieval-only mode. ACG reports deterministic gold-evidence recall under exact byte limits. The
scores are not directly comparable.

- [Context Mode benchmark](https://github.com/mksglu/context-mode/blob/main/bench/README.md)
- [Agent Memory Benchmark](https://github.com/hindsightai/agent-memory-benchmark)

Fixtures: [`data/benchmarks/manifest.json`](../data/benchmarks/manifest.json) · frozen recall floors: [`baselines.json`](../data/benchmarks/baselines.json) (default), [`baselines_scale.json`](../data/benchmarks/baselines_scale.json) (scale), [`baselines_props.json`](../data/benchmarks/baselines_props.json) (props) · published snapshot: [`published_metrics.json`](../data/benchmarks/published_metrics.json) (checked locally).

```bash
acg bench | tee /tmp/bench.json
python eval/check_bench_report.py /tmp/bench.json   # published-metric parity (FTS + hybrid)
pytest tests/test_bench_manifest.py tests/test_bench_baselines.py tests/test_bench_baselines_hybrid.py tests/test_baselines_manifest.py tests/test_bench_baselines_scale.py tests/test_baselines_scale_manifest.py tests/test_bench_baselines_props.py tests/test_baselines_props_manifest.py tests/test_published_metrics.py -q
```

Faster local FTS-only (not full smoke suite): `acg bench --fts-only` + `check_bench_report.py --fts-only` — see [EMBEDDINGS.md](EMBEDDINGS.md).

Refresh the published snapshot after intentional recall changes:

```bash
python eval/refresh_published_metrics.py
python eval/refresh_published_metrics.py --include-scale   # scale tier only
python eval/refresh_published_metrics.py --include-props-embedding
```

Each refresh (unless `--skip-recall-report`) rewrites [`RECALL_REPORT.md`](../data/benchmarks/RECALL_REPORT.md) and runs `check_published_recall_report.py`.

Scale tier snapshot: [`published_metrics_scale.json`](../data/benchmarks/published_metrics_scale.json). Props embedding tier: [`published_metrics_props.json`](../data/benchmarks/published_metrics_props.json) (`acg bench --include-props-embedding`).

## Published recall@gold (2026-12-21)

| Fixture | Gold IDs | recall@gold (FTS+graph) | Nodes returned† | Task |

† **Nodes returned** = bench metric `node_count` (context result size), not total JSONL ingest rows. Fixture notes below describe graph size where different.
|---------|----------|-------------------------|----------------|------|
| `auth-middleware` | 3 | **1.0** | 5 | payments auth middleware |
| `decision-chain` | 3 | **1.0** | 5 | rollback oncall api gateway |
| `multi-tenant` | 3 | **1.0** | 4 | gateway rate limit runbook |
| `service-mesh` | 4 | **1.0** | 6 | checkout latency observability trace |
| `release-train` | 4 | **1.0** | 7 | canary release gate oncall pipeline runbook |
| `access-audit-ladder` | 4 | **1.0** | 8 | privileged access review oncall audit trail |
| `config-drift-ladder` | 4 | **1.0** | 7 | feature flag drift oncall rollback runbook |
| `supply-chain-ladder` | 4 | **1.0** | 6 | third party dependency audit oncall sbom trail |
| `privacy-audit-ladder` | 4 | **1.0** | 6 | data subject access request oncall privacy audit trail |
| `dr-drill-ladder` | 4 | **1.0** | 6 | disaster recovery failover drill oncall runbook |
| `slo-burn-ladder` | 4 | **1.0** | 6 | error budget burn SLO oncall escalation runbook |
| `secrets-rotation-ladder` | 4 | **1.0** | 6 | API credential rotation oncall audit trail |
| `change-freeze-ladder` | 4 | **1.0** | 6 | production change freeze oncall exception audit trail |
| `vendor-review-ladder` | 4 | **1.0** | 6 | SaaS vendor security review oncall audit trail |
| `model-governance-ladder` | 4 | **1.0** | 7 | production ML model approval oncall audit trail |
| `api-deprecation-ladder` | 4 | **1.0** | 7 | public API sunset deprecation oncall audit trail |
| `identity-federation-ladder` | 4 | **1.0** | 7 | enterprise SSO federation oncall audit trail |
| `data-retention-ladder` | 4 | **1.0** | 7 | customer data retention deletion oncall audit trail |
| `encryption-key-ladder` | 4 | **1.0** | 6 | encryption key rotation oncall audit trail |
| `network-segmentation-ladder` | 4 | **1.0** | 7 | network segmentation zero trust oncall audit trail |
| `container-image-ladder` | 4 | **1.0** | 6 | container image scan digest pin oncall audit trail |
| `finops-budget-ladder` | 4 | **1.0** | 7 | cloud budget cap FinOps oncall audit trail |
| `certificate-lifecycle-ladder` | 4 | **1.0** | 7 | TLS certificate renewal PKI oncall audit trail |
| `webhook-signing-ladder` | 4 | **1.0** | 7 | webhook HMAC signing rotation oncall audit trail |
| `break-glass-ladder` | 4 | **1.0** | 7 | emergency break-glass production access oncall audit trail |
| `sandbox-egress-ladder` | 4 | **1.0** | 7 | ML sandbox outbound egress oncall audit trail |
| `audit-export-ladder` | 4 | **1.0** | 7 | regulated audit log export oncall audit trail |
| `immutable-backup-ladder` | 4 | **1.0** | 7 | regulated immutable backup oncall recovery audit trail |
| `privileged-session-ladder` | 4 | **1.0** | 7 | privileged production session oncall audit trail |
| `incident-ladder` | 4 | **1.0** | 10 | fraud detection oncall pipeline |
| `data-platform-stress` | 4 | **1.0** | 9 | lineage catalog oncall runbook backfill |
| `synthetic-hub-40` | 5 | **1.0** | 12 | oncall service hub runbook policy trace |

**Hybrid embedding (`acg-hash-v1`):** `acg bench` emits `all_fixtures_hybrid_embedding`; every fixture has matching rows in `fixtures_hybrid_embedding` inside [`published_metrics.json`](../data/benchmarks/published_metrics.json) (schema v2); all **1.0** as of 2026-12-21. Sketch column: `with_embedding`.

**Gates:** `min_recall_at_gold` **0.66** per fixture; pytest + local [`eval/check_bench_report.py`](../eval/check_bench_report.py) pin live bench JSON to `published_metrics` (default **64** recall rows). Scale tier: `published_metrics_scale.json` via `acg bench --include-scale` and its local report check. Props tier: `published_metrics_props.json` (+ **2** recall rows for `auth-middleware-props-supplied`) via `acg bench --include-props-embedding`. Cross-tag diff: [`eval/diff_bench_reports.py`](../eval/diff_bench_reports.py) (default + `hybrid:` fixture keys).

### Props embedding tier (`published_metrics_props.json`)

| Fixture | Gold IDs | recall@gold (FTS+graph) | Nodes returned | Task |
|---------|----------|-------------------------|----------------|------|
| `auth-middleware-props-supplied` | 3 | **1.0** | 5 | payments auth middleware |

Vectors live in JSONL `props._acg_embedding`; provider `props-supplied-v1`. See [EMBEDDINGS.md](EMBEDDINGS.md).

## Fixture notes

### `auth-middleware`

Gold: `function:auth-middleware`, `service:checkout-api`, `team:payments`.

### `auth-middleware-props-supplied`

Same gold set as `auth-middleware` with BYO embeddings in node props (`props-supplied-v1`); checked separately by the local props-embedding benchmark.

### `multi-tenant`

One JSONL with `tenant-a` and `tenant-b` (`multi_namespace: true`). Bench queries **tenant-a** only.

### `decision-chain`

Namespace `bench` — decision / doc / entity chain for rollback and oncall vocabulary.

### `service-mesh`

~12 nodes with HR/inventory distractors; exercises larger graph recall.

### `release-train`

~11 JSONL nodes (marketing/HR distractors); canary gate + pipeline trace + release oncall runbook vocabulary.

### `access-audit-ladder`

~11 JSONL nodes (vendor/blog distractors); IAM privileged-access review + security oncall audit vocabulary.

### `config-drift-ladder`

~11 JSONL nodes (analytics/checkout distractors); feature-flag governance drift + config platform oncall vocabulary.

### `supply-chain-ladder`

~11 JSONL nodes (mobile/docs distractors); third-party SBOM audit + supply chain oncall vocabulary.

### `privacy-audit-ladder`

~11 JSONL nodes (marketing/status distractors); DSAR / retention policy + privacy oncall vocabulary.

### `dr-drill-ladder`

~11 JSONL nodes (analytics/wiki distractors); regional failover RTO policy + DR oncall vocabulary.

### `slo-burn-ladder`

~11 JSONL nodes (marketing/batch distractors); error budget burn escalation policy + SLO oncall vocabulary.

### `secrets-rotation-ladder`

~11 JSONL nodes (HR/CDN distractors); credential rotation policy + secrets oncall vocabulary.

### `change-freeze-ladder`

~11 JSONL nodes (docs/chat distractors); year-end change freeze exception policy + change oncall vocabulary.

### `vendor-review-ladder`

~11 JSONL nodes (chat/careers distractors); SaaS vendor questionnaire policy + vendor security oncall vocabulary.

### `model-governance-ladder`

~11 JSONL nodes (feature store/wiki distractors); production model approval policy + ML governance oncall vocabulary.

### `api-deprecation-ladder`

~11 JSONL nodes (mobile SDK/blog distractors); API sunset window policy + API platform oncall vocabulary.

### `identity-federation-ladder`

~11 JSONL nodes (HR portal/partner extranet distractors); IdP federation review policy + identity oncall vocabulary.

### `data-retention-ladder`

~11 JSONL nodes (marketing lake/legal portal distractors); PII retention-window policy + privacy oncall vocabulary.

### `encryption-key-ladder`

~11 JSONL nodes (batch ETL/status page distractors); KMS key-rotation policy + encryption oncall vocabulary.

### `network-segmentation-ladder`

~11 JSONL nodes (analytics VPC/docs site distractors); east-west segmentation policy + network oncall vocabulary.

### `container-image-ladder`

~11 JSONL nodes (CI runner pool/internal wiki distractors); immutable digest container deploy policy + registry oncall vocabulary.

### `finops-budget-ladder`

~11 JSONL nodes (finance warehouse/team portal distractors); cloud spend cap policy + FinOps oncall vocabulary.

### `certificate-lifecycle-ladder`

~11 JSONL nodes (internal CA/status page distractors); production TLS renewal policy + PKI oncall vocabulary.

### `webhook-signing-ladder`

~11 JSONL nodes (partner registry/developer docs distractors); webhook HMAC signing rotation policy + security oncall vocabulary.

### `break-glass-ladder`

~11 JSONL nodes (identity provider/internal wiki distractors); emergency break-glass production access policy + security oncall vocabulary.

### `sandbox-egress-ladder`

~11 JSONL nodes (egress firewall/research portal distractors); ML sandbox outbound egress policy + security oncall vocabulary.

### `audit-export-ladder`

~11 JSONL nodes (SIEM gateway/legal portal distractors); regulated audit log export policy + compliance oncall vocabulary.

### `immutable-backup-ladder`

~11 JSONL nodes (restore orchestrator/status portal distractors); immutable backup object-lock policy + recovery oncall vocabulary.

### Policy ladder factory (Q3)

Register presets in [`src/acg/policy_ladder.py`](../src/acg/policy_ladder.py) and regenerate JSONL:

```bash
python scripts/generate_policy_ladder.py --preset audit-export-ladder --out examples/benchmark/audit-export-ladder.jsonl
```

Local check: [`eval/check_policy_ladder_presets.py`](../eval/check_policy_ladder_presets.py). Release caps: [RELEASE_DISCIPLINE.md](RELEASE_DISCIPLINE.md).

### `privileged-session-ladder`

~11 JSONL nodes (session recorder/ops dashboard distractors); privileged production access policy + PAM oncall vocabulary.

### `incident-ladder`

22 nodes (fraud/payments/mobile distractors); exercises recall on a denser platform graph.

### `data-platform-stress`

33 nodes (data-platform distractors); stress-tests FTS+graph and hybrid embedding recall gates.

### `synthetic-hub-40` (generator)

**40 nodes** from `scripts/generate_synthetic_bench.py` (`src/acg/synthetic_bench.py`). Regenerate:

```bash
python scripts/generate_synthetic_bench.py \
  --out examples/benchmark/synthetic-hub-40.jsonl \
  --distractor-entities 30 --distractor-knowledge 5 --seed 40 \
  --print-manifest
python eval/refresh_published_metrics.py
```

`tests/test_synthetic_bench.py` asserts the checked-in JSONL matches the generator output.

**Scale tier (opt-in):** `synthetic-hub-60` / `synthetic-hub-80` / `synthetic-hub-100` / `synthetic-hub-120` / `synthetic-hub-140` / `synthetic-hub-160` / `synthetic-hub-180` / `synthetic-hub-200` / `synthetic-hub-220` / `synthetic-hub-240` / `synthetic-hub-260` / `synthetic-hub-280` / `synthetic-hub-300` / `synthetic-hub-320` / `synthetic-hub-340` / `synthetic-hub-360` / `synthetic-hub-380` / `synthetic-hub-400` / `synthetic-hub-420` (`tier: scale` in manifest). Run:

```bash
acg bench --include-scale
# or: ACG_BENCH_INCLUDE_SCALE=1 pytest tests/test_scale_fixtures.py -q
```

Presets: `hub-60`, `hub-80`, `hub-100`, `hub-120`, `hub-140`, `hub-160`, `hub-180`, `hub-200`, `hub-220`, `hub-240`, `hub-260`, `hub-280`, `hub-300`, `hub-320`, `hub-340`, `hub-360`, `hub-380`, `hub-400`, `hub-420` — e.g. `python scripts/generate_synthetic_bench.py --preset hub-420 --out examples/benchmark/synthetic-hub-420.jsonl --tier scale`

## Discover portfolio

Multi-fixture portable summary (**52** discover profiles / **156** tasks: full bench manifest; props + scale tiers use `portfolio_namespace`): [`examples/discover/summary-portfolio.json`](../examples/discover/summary-portfolio.json) via `acg export-discover --portfolio`. Local gates: `check_discover_portfolio_golden.py`, `check_discover_portfolio_profiles.py` — see [TRACE_BENCH.md](TRACE_BENCH.md) and [PORTFOLIO_UPSTREAM.md](PORTFOLIO_UPSTREAM.md).
