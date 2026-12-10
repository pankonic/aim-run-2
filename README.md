# aim-run-2

Private research project: thick-SiN photonic ICs for AIM Photonics run 2. Governance: `CLAUDE.md`;
records: `../development/` (outside the repository, no version history).

## Setup
    uv sync --locked
    cp config.example.toml config.local.toml   # set KLAYOUT_EXE (AIM_PDK_ROOT only to override the in-repo PDK folder); ignored by git
    uv run pytest
    uv run python main.py --help

The foundry KLayout files are tracked unmodified in `aim_run2_pdk/klayout/`: never edited, never read by AI sessions. Generated dies are in
`out/gds/`; the retired AIM_RUN_2 dies are in `archive/aim_run_2/`; design values are in `configs/`.

## GDSFactory+ (GF+) entries
GF+ manages some entries in `pyproject.toml` and `uv.lock` (the `gdsfactoryplus` dependency, its constraint, overrides and required
environments, and `[tool.gdsfactoryplus.pdk]`). They are left exactly as GF+ wrote them so that it stops rewriting the files. Our code
does not import `gdsfactoryplus` or `jax` (a test checks it). The lock revision is written by GF+'s bundled uv.
Packaging is local only: `uv sync` installs the project editable; never upload it (the classifier `Private :: Do Not Upload` blocks PyPI).
