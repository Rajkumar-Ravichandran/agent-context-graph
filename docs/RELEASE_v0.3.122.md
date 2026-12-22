# Release v0.3.122 — Tag verify + hub one-shot

## Highlights

- **`gh_verify_tag_workflows.sh vX.Y.Z`** resolves the tag commit (no need to check out the tag); **`--wait`** polls until **ci**, **publish**, and **portfolio-upstream** finish.
- **`hub_release_sync.sh`** — `HUB_ROOT` + twist text → companion version bump + `TREND_LEDGER.jsonl` row.

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.122`.