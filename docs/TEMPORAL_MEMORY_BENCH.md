# Temporal memory noise benchmark

`acg bench-temporal-memory` checks point-in-time lookup and context retrieval
against synthetic project facts. Each scenario has three versions of a fact.
The noisy copy adds 12 draft memories in the same namespace: six are still
valid at query time, and six have expired. The context query uses a term that
appears only in a historical revision. The benchmark checks clean and noisy
results at that point in time.

Run it locally:

```bash
acg bench-temporal-memory
```

The JSON report includes:

- direct point-in-time lookup correctness in clean and noisy stores;
- exact historical revision provenance;
- context recall at five before and after distractors; and
- mean reciprocal rank at five before and after distractors;
- the share of scenarios with an active distractor in the top five;
- the share of top-five slots used by active distractors;
- the active-distractor slot rate after optional exact-memory deduplication; and
- leakage of expired distractors into historical context.

All records and timestamps are synthetic and deterministic. The command makes
no model or network calls and does not alter the existing recall baselines.
This benchmark measures local lookup and evidence retrieval. It does not score
generated answers, user data, production latency, or general memory quality.
Direct lookup uses known node IDs. The context rank metrics measure retrieval from
the task text. Recall and reciprocal rank alone can hide context pollution. In
the current deterministic scenario, the target remains at rank one, but active
keyword-matching distractors occupy 80% of the returned top-five slots. The
benchmark reports this limitation instead of treating target recall as a full
measure of context quality. Expired distractors must not appear in the
point-in-time result.

The benchmark also measures an opt-in `deduplicate_exact` context filter. It removes repeated,
isolated memory nodes with identical labels, properties, and validity windows. It keeps nodes with
graph links and reports removed IDs. In this synthetic case, the filter reduces active-distractor
slots from 80% to 20%. One distinct distractor remains, so this result does not show semantic
relevance or broad memory quality. The default context behavior remains unchanged.

The evaluation design takes inspiration from public agent-memory evaluations
that include temporal facts and irrelevant-history distractors. It uses
independently authored cases and does not use another benchmark's data or code:
[Agent Memory Leaderboard](https://github.com/AML-memory/agent-memory-leaderboard).

Recent memory-system work also treats duplicate consolidation as a useful operation. Hindsight
describes deduplication of near-identical observations in its v0.8 release. This filter is narrower:
it merges only exact matching isolated memory content, keeps linked nodes, and measures its effect
with a deterministic local benchmark. See the [Hindsight release overview](https://hindsight.ai/oss/blog/2026/12/14/happy-birthday-hindsight).
