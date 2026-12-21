# Release v0.3.26 — tier snapshot metadata gates

December 2026 · Apache-2.0

## Highlights

- **`published_metrics_scale.json`** must set `tier: scale`.
- **Default snapshot** — `sketch_with_embedding` aligned to `auth-middleware` manifest (`task`, `gold_count`).
- Part of the broader **`check_published_metrics_files`** manifest parity stack (ids, tasks, gold counts, min recall).

Bench recalls unchanged unless maintainers run `refresh_published_metrics.py`.

## Verify

```bash
python eval/check_published_metrics_files.py
pytest -q
```

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.26`.