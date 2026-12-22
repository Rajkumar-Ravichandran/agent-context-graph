# ACG published recall report

## Default tier (FTS + hybrid)

- **Metrics:** `data/benchmarks/published_metrics.json`
- **Fixtures:** 32
- **Min recall (FTS):** 1.0
- **Min recall (hybrid):** 1.0
- **Below per-fixture floor:** none

### FTS + graph

- `access-audit-ladder` — **1.0** — privileged access review oncall audit trail
- `api-deprecation-ladder` — **1.0** — public API sunset deprecation oncall audit trail
- `audit-export-ladder` — **1.0** — regulated audit log export oncall audit trail
- `auth-middleware` — **1.0** — payments auth middleware
- `break-glass-ladder` — **1.0** — emergency break-glass production access oncall audit trail
- `certificate-lifecycle-ladder` — **1.0** — TLS certificate renewal PKI oncall audit trail
- `change-freeze-ladder` — **1.0** — production change freeze oncall exception audit trail
- `config-drift-ladder` — **1.0** — feature flag drift oncall rollback runbook
- `container-image-ladder` — **1.0** — container image scan digest pin oncall audit trail
- `data-platform-stress` — **1.0** — lineage catalog oncall runbook backfill
- `data-retention-ladder` — **1.0** — customer data retention deletion oncall audit trail
- `decision-chain` — **1.0** — rollback oncall api gateway
- `dr-drill-ladder` — **1.0** — disaster recovery failover drill oncall runbook
- `encryption-key-ladder` — **1.0** — encryption key rotation oncall audit trail
- `finops-budget-ladder` — **1.0** — cloud budget cap FinOps oncall audit trail
- `identity-federation-ladder` — **1.0** — enterprise SSO federation oncall audit trail
- `immutable-backup-ladder` — **1.0** — regulated immutable backup oncall recovery audit trail
- `incident-ladder` — **1.0** — fraud detection oncall pipeline
- `model-governance-ladder` — **1.0** — production ML model approval oncall audit trail
- `multi-tenant` — **1.0** — gateway rate limit runbook
- `network-segmentation-ladder` — **1.0** — network segmentation zero trust oncall audit trail
- `privacy-audit-ladder` — **1.0** — data subject access request oncall privacy audit trail
- `privileged-session-ladder` — **1.0** — privileged production session oncall audit trail
- `release-train` — **1.0** — canary release gate oncall pipeline runbook
- `sandbox-egress-ladder` — **1.0** — ML sandbox outbound egress oncall audit trail
- `secrets-rotation-ladder` — **1.0** — API credential rotation oncall audit trail
- `service-mesh` — **1.0** — checkout latency observability trace
- `slo-burn-ladder` — **1.0** — error budget burn SLO oncall escalation runbook
- `supply-chain-ladder` — **1.0** — third party dependency audit oncall sbom trail
- `synthetic-hub-40` — **1.0** — oncall service hub runbook policy trace
- `vendor-review-ladder` — **1.0** — SaaS vendor security review oncall audit trail
- `webhook-signing-ladder` — **1.0** — webhook HMAC signing rotation oncall audit trail

### Hybrid embedding

- `access-audit-ladder` — **1.0** — privileged access review oncall audit trail
- `api-deprecation-ladder` — **1.0** — public API sunset deprecation oncall audit trail
- `audit-export-ladder` — **1.0** — regulated audit log export oncall audit trail
- `auth-middleware` — **1.0** — payments auth middleware
- `break-glass-ladder` — **1.0** — emergency break-glass production access oncall audit trail
- `certificate-lifecycle-ladder` — **1.0** — TLS certificate renewal PKI oncall audit trail
- `change-freeze-ladder` — **1.0** — production change freeze oncall exception audit trail
- `config-drift-ladder` — **1.0** — feature flag drift oncall rollback runbook
- `container-image-ladder` — **1.0** — container image scan digest pin oncall audit trail
- `data-platform-stress` — **1.0** — lineage catalog oncall runbook backfill
- `data-retention-ladder` — **1.0** — customer data retention deletion oncall audit trail
- `decision-chain` — **1.0** — rollback oncall api gateway
- `dr-drill-ladder` — **1.0** — disaster recovery failover drill oncall runbook
- `encryption-key-ladder` — **1.0** — encryption key rotation oncall audit trail
- `finops-budget-ladder` — **1.0** — cloud budget cap FinOps oncall audit trail
- `identity-federation-ladder` — **1.0** — enterprise SSO federation oncall audit trail
- `immutable-backup-ladder` — **1.0** — regulated immutable backup oncall recovery audit trail
- `incident-ladder` — **1.0** — fraud detection oncall pipeline
- `model-governance-ladder` — **1.0** — production ML model approval oncall audit trail
- `multi-tenant` — **1.0** — gateway rate limit runbook
- `network-segmentation-ladder` — **1.0** — network segmentation zero trust oncall audit trail
- `privacy-audit-ladder` — **1.0** — data subject access request oncall privacy audit trail
- `privileged-session-ladder` — **1.0** — privileged production session oncall audit trail
- `release-train` — **1.0** — canary release gate oncall pipeline runbook
- `sandbox-egress-ladder` — **1.0** — ML sandbox outbound egress oncall audit trail
- `secrets-rotation-ladder` — **1.0** — API credential rotation oncall audit trail
- `service-mesh` — **1.0** — checkout latency observability trace
- `slo-burn-ladder` — **1.0** — error budget burn SLO oncall escalation runbook
- `supply-chain-ladder` — **1.0** — third party dependency audit oncall sbom trail
- `synthetic-hub-40` — **1.0** — oncall service hub runbook policy trace
- `vendor-review-ladder` — **1.0** — SaaS vendor security review oncall audit trail
- `webhook-signing-ladder` — **1.0** — webhook HMAC signing rotation oncall audit trail

## Scale tier

- **Metrics:** `data/benchmarks/published_metrics_scale.json`
- **Fixtures:** 19
- **Min recall (FTS):** 1.0
- **Min recall (hybrid):** 1.0
- **Below per-fixture floor:** none

### FTS + graph

- `synthetic-hub-100` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-120` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-140` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-160` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-180` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-200` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-220` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-240` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-260` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-280` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-300` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-320` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-340` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-360` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-380` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-400` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-420` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-60` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-80` — **1.0** — oncall service hub runbook policy trace

### Hybrid embedding

- `synthetic-hub-100` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-120` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-140` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-160` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-180` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-200` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-220` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-240` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-260` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-280` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-300` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-320` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-340` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-360` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-380` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-400` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-420` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-60` — **1.0** — oncall service hub runbook policy trace
- `synthetic-hub-80` — **1.0** — oncall service hub runbook policy trace

## Props embedding tier (BYO hybrid)

- **Metrics:** `data/benchmarks/published_metrics_props.json`
- **Fixtures:** 1
- **Min recall (FTS):** 1.0
- **Min recall (hybrid):** 1.0
- **Embedding provider:** `props-supplied-v1`
- **Below per-fixture floor:** none

### FTS + graph

- `auth-middleware-props-supplied` — **1.0** — payments auth middleware

### Hybrid embedding

- `auth-middleware-props-supplied` — **1.0** — payments auth middleware

## CI gate

- **Below baseline (any tier):** none
