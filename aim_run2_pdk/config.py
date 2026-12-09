"""Local path configuration: environment variables override config.local.toml."""

import os
import tomllib
from pathlib import Path

KEYS = ("AIM_PDK_ROOT", "AIM_PAPERS_ROOT", "AIM_REFERENCE_ROOT", "AIM_VAULT_ROOT", "KLAYOUT_EXE")
REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PDK_ROOT = Path(__file__).resolve().parent / "klayout"  # local foundry files (git-ignored by file type)


def load_config(path: Path | None = None) -> dict[str, str]:
    """Return the configured keys; missing keys are absent from the result."""
    path = path or REPO_ROOT / "config.local.toml"
    values: dict[str, str] = {}
    if path.is_file():
        with path.open("rb") as f:
            data = tomllib.load(f)
        values = {k: str(data[k]) for k in KEYS if k in data}
    values.update({k: os.environ[k] for k in KEYS if os.environ.get(k)})
    if "AIM_PDK_ROOT" not in values and DEFAULT_PDK_ROOT.is_dir():
        values["AIM_PDK_ROOT"] = str(DEFAULT_PDK_ROOT)
    return values
