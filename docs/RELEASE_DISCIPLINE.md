# Release discipline (Phase F+ Q4)

Eval spine is **saturated**. New releases should ship **primitives and operability** (need-graph gates, recall reports, generator tooling), not manifest cardinality by default.

## Caps (`data/benchmarks/release_policy.json`)

| Knob | Meaning |
|------|---------|
| `default_fixture_cap` | Max default-tier manifest fixtures without opt-in |
| `scale_hub_seed_cap` | Max `hub-*` scale preset seed without opt-in |

CI: [`eval/check_release_policy.py`](../eval/check_release_policy.py) (in `ci_smoke.sh`).

## Opt-in environment variables

| Variable | When |
|----------|------|
| `ALLOW_DEFAULT_FIXTURE_BUMP=1` | Raising default fixture count above cap (new policy ladder, stress fixture, etc.) |
| `ALLOW_SCALE_BUMP=1` | Adding `synthetic-hub-*` scale tier above seed cap |

After a deliberate bump, **raise the caps** in `release_policy.json` in the same commit so main stays green without env vars.

## Policy ladders (Q3)

Do **not** hand-edit JSONL for new 11-node policy benches. Register a [`PolicyLadderSpec`](../src/acg/policy_ladder.py) preset and run:

```bash
python scripts/generate_policy_ladder.py --preset my-ladder-id --out examples/benchmark/my-ladder-id.jsonl
```

Gate: [`eval/check_policy_ladder_presets.py`](../eval/check_policy_ladder_presets.py). All template `*-ladder` fixtures (excluding `incident-ladder`, `release-train`, scale tier) must biject with JSONL-derived presets (`unregistered_policy_ladders: 0`).

## Tag checklist

[`scripts/tag_release_checklist.sh`](../scripts/tag_release_checklist.sh) runs `ci_smoke` and reminds about Q4 env vars when expanding eval.