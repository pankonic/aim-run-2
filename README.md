# aim-run-2

Private research project: thick-SiN photonic ICs for AIM Photonics run 2. Governance: `CLAUDE.md`;
records: `docs/development/`.

## Setup
    uv sync --locked
    cp config.example.toml config.local.toml   # then edit local paths (ignored by git)
    uv run pytest
    uv run python main.py --help

Confidential foundry files stay outside this repository (see ADR-0002).
