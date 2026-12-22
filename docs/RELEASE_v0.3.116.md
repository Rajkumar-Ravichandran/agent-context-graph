# Release v0.3.116 — Phase F+ acceptance script

## Highlights

- **`scripts/phase_f_plus_acceptance.sh`** — runs ROADMAP Q1–Q2 pytest slice, `acg recall-report --check`, recall markdown gate, policy ladder factory, and release policy caps (~seconds vs full `ci_smoke`).
- **`docs/RELEASE_DISCIPLINE.md`** — Q2 published recall maintainer notes.

```bash
./scripts/phase_f_plus_acceptance.sh
```

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.116`.