# Publishing and installs

Install from a release tag or from the main branch:

```bash
pip install "agent-context-graph @ git+https://github.com/Rajkumar-Ravichandran/agent-context-graph@v0.3.17"
```

For development, clone the repository and install its development dependencies:

```bash
pip install -e ".[dev]"
```

The wheel and source distribution include `benchmark_manifest.json`, `discover_profiles.json`,
and `published_benchmarks/*`. These files support `acg bench`, `acg export-discover --portfolio`,
and `acg recall-report` after installation.

## Local package checks

The repository does not build, test, or upload packages with hosted automation. Run the package
checks in a disposable virtual environment:

```bash
python3 -m venv .venv-release
source .venv-release/bin/activate
python -m pip install build twine
./scripts/build_wheel_smoke.sh
deactivate
```

Remove `.venv-release` after the check. The script builds a wheel, runs `twine check`, installs
the wheel, and checks packaged data and version parity.

## Manual release

Update the package version, run `./scripts/tag_release_checklist.sh`, and create the release tag.
Create a GitHub Release and upload a package only when you choose to do so. For PyPI, use
`python -m twine upload dist/*` from an isolated release environment. Keep the API token in the
environment or a credential manager. Do not add it to this repository.
