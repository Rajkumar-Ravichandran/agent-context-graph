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
- mean reciprocal rank at five before and after distractors.

All records and timestamps are synthetic and deterministic. The command makes
no model or network calls and does not alter the existing recall baselines.
This benchmark measures local lookup and evidence retrieval. It does not score
generated answers, user data, production latency, or general memory quality.
Direct lookup uses known node IDs. The context rank metrics measure retrieval from
the task text.

The evaluation design takes inspiration from public agent-memory evaluations
that include temporal facts and irrelevant-history distractors. It uses
independently authored cases and does not use another benchmark's data or code:
[Agent Memory Leaderboard](https://github.com/AML-memory/agent-memory-leaderboard).
