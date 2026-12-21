# Release v0.3.16 — release ops & tag workflow chain

Apache-2.0 · December 2026

## Highlights

- **ROADMAP maintenance table** — phases AD–AM consolidated; execution log preserved.
- **`scripts/tag_release_checklist.sh`** — post-tag local verification + hub reminders ([HUB_SYNC.md](HUB_SYNC.md)).
- **PRIMITIVES** — CI eval gate pointers (`check_bench_report`, portfolio upstream, naming policy).
- **First full tag chain after AM:** on **`v0.3.16`**, GitHub **ci**, **publish** (wheel dry-run), and **portfolio-upstream** (TraceBench + KGA) all green.

Prior: [v0.3.15](RELEASE_v0.3.15.md) maintainer ergonomics · [v0.3.14](RELEASE_v0.3.14.md) hybrid bench CI.

## Maintainer

```bash
./scripts/tag_release_checklist.sh
```

## Non-goals

No new bench fixtures or discover profiles in this patch (eval scope unchanged at **21** portfolio tasks, **7** default benches).