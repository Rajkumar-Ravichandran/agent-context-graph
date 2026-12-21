# Publishing & installs

**Recommended:** install from a release tag or `main`:

```bash
pip install "agent-context-graph @ git+https://github.com/Rajkumar-Ravichandran/agent-context-graph@v0.3.16"
# dev:
pip install -e ".[dev]"   # from a clone
```

Wheel/sdist includes packaged `benchmark_manifest.json` and `discover_profiles.json` so `acg bench` and `export-discover --portfolio` work without a full source tree.

## PyPI (optional, maintainer)

Every **`v*` tag push** runs the [publish workflow](../.github/workflows/publish.yml) **build** job: `python -m build`, `twine check`, and packaged-data pytest — no secrets required (dry-run).

To upload wheels, run **Publish** via `workflow_dispatch` with input **upload** enabled, after a green tag build, with repository secrets:

- `PYPI_API_TOKEN` — upload to PyPI
- `TEST_PYPI_API_TOKEN` — optional dry-run on TestPyPI when the workflow input `testpypi` is true

Local build smoke (same gates as tag build job):

```bash
pip install build twine
./scripts/build_wheel_smoke.sh
```

Bump `version` in `pyproject.toml`, tag (`git tag v0.3.x`), push tag, then dispatch publish after `./scripts/ci_smoke.sh` passes.