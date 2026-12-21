# Release v0.3.24 — published metrics ↔ manifest parity

December 2026 · Apache-2.0

## Highlights

- **`check_published_metrics_files`** — fixture ids per tier match `manifest.json`; `task` strings match manifest rows.
- **`test_primitives_doc.py`** — cited regression tests in [PRIMITIVES.md](PRIMITIVES.md) exist.

Recall numbers and discover portfolio scope unchanged from **v0.3.23**.

## Verify

```bash
python eval/check_published_metrics_files.py
./scripts/eval_spine_checks.sh
pytest -q
```

Tag chain: **ci** + **publish** + **portfolio-upstream** on `v0.3.24`.