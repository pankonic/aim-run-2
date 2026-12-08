"""Rule values and assumptions, read at run time from an ignored local TOML file (see rules.example.toml)."""

import tomllib
from dataclasses import dataclass, fields
from pathlib import Path

from layout.config import REPO_ROOT

DEFAULT_PATH = REPO_ROOT / ".local" / "rules.local.toml"


@dataclass(frozen=True)
class Rules:
    """Foundry rule values (um). Field names are descriptive; values come from the local file."""

    wg_min_width: float
    wg_min_space: float
    wg_rec_space: float
    heater_min_width: float
    heater_min_space: float
    heater_min_area: float
    via_size: float
    via_space: float
    via_in_line: float
    via_in_metal: float
    line_min_width: float
    line_min_space: float
    line_min_area: float
    to_diam: float
    diam_overlap_min: float
    diam_overlap_max: float
    opening_min_width: float
    opening_space: float
    opening_min_area: float
    opening_in_line: float
    opening_required_area: float


@dataclass(frozen=True)
class Assumptions:
    """Values chosen by ENGINEERING, labeled 'assumed' in metadata (not foundry values)."""

    pad_size: float
    pad_pitch: float
    opening_margin_extra: float
    heater_width: float
    via_pitch: float
    patch_margin: float
    facet_overlap: float
    diam_overlap_margin: float


def _build(cls, table: dict, table_name: str):
    names = [f.name for f in fields(cls)]
    missing = [n for n in names if n not in table]
    if missing:
        raise KeyError(f"[{table_name}] is missing keys: {missing}")
    return cls(**{n: float(table[n]) for n in names})


def load_rules(path: str | Path = DEFAULT_PATH) -> tuple[Rules, Assumptions]:
    data = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    return _build(Rules, data.get("rules", {}), "rules"), _build(
        Assumptions, data.get("assumed", {}), "assumed"
    )
