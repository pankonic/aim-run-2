# aim-run-2

Private research project: thick-SiN photonic ICs for AIM Photonics run 2. Governance: `CLAUDE.md`;
records: `docs/development/`.

## Setup
    uv sync --locked
    cp config.example.toml config.local.toml   # then edit local paths (ignored by git)
    uv run pytest
    uv run python main.py --help

Confidential foundry files stay outside this repository (see ADR-0002).

## GDSFactory+ (GF+) entries
GF+ manages some entries in `pyproject.toml` and `uv.lock` (the `gdsfactoryplus` dependency, its constraint, overrides and required
environments, and `[tool.gdsfactoryplus.pdk]`). They are left exactly as GF+ wrote them so that it stops rewriting the files. Our code
does not import `gdsfactoryplus` or `jax` (a test checks it). The lock revision is written by GF+'s bundled uv.
Packaging is local only: `uv sync` installs the project editable; never upload it (the classifier `Private :: Do Not Upload` blocks PyPI).
