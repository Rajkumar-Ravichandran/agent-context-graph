# Publishing & installs

**Recommended:** install from a release tag or `main`:

```bash
pip install "agent-context-graph @ git+https://github.com/Rajkumar-Ravichandran/agent-context-graph@v0.3.11"
# dev:
pip install -e ".[dev]"   # from a clone
```

Wheel/sdist includes packaged `benchmark_manifest.json` and `discover_profiles.json` so `acg bench` and `export-discover --portfolio` work without a full source tree.

## PyPI (optional, maintainer)

CI does not auto-publish. Maintainers may run the **Publish** workflow (`workflow_dispatch`) after a green `v*` tag build, with repository secrets:

- `PYPI_API_TOKEN` — upload to PyPI
- `TEST_PYPI_API_TOKEN` — optional dry-run on TestPyPI when the workflow input `testpypi` is true

Local build smoke:

```bash
pip install build twine
python -m build
twine check dist/*
```

Bump `version` in `pyproject.toml`, tag (`git tag v0.3.x`), push tag, then dispatch publish after `./scripts/ci_smoke.sh` passes.