"""Technology constraints for this project's PDK, read at run time from an ignored local TOML (see rules.example.toml)."""

import tomllib
from pathlib import Path

from layout.constraints import (
    ASSUMPTION_KEYS,
    CONSTRAINT_KEYS,
    Assumptions,
    Constraints,
    LayoutConstraints,
)
from pdk.config import REPO_ROOT

DEFAULT_PATH = REPO_ROOT / ".local" / "rules.local.toml"


def _table(table: dict, keys: tuple[str, ...], name: str) -> dict[str, float]:
    missing = [k for k in keys if k not in table]
    if missing:
        raise KeyError(f"[{name}] is missing keys: {missing}")
    return {k: float(table[k]) for k in keys}


def load_constants(path: str | Path = DEFAULT_PATH) -> dict[str, float]:
    """Flat dict of constraint and assumption values, ready for gf.Pdk(constants=...)."""
    data = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    return {
        **_table(data.get("rules", {}), CONSTRAINT_KEYS, "rules"),
        **_table(data.get("assumed", {}), ASSUMPTION_KEYS, "assumed"),
    }


def load_layout_constraints(path: str | Path = DEFAULT_PATH) -> LayoutConstraints:
    """The typed constants object a PDK passes to gf.Pdk(constants=...)."""
    return LayoutConstraints(**load_constants(path))


def load_rules(path: str | Path = DEFAULT_PATH) -> tuple[Constraints, Assumptions]:
    c = load_constants(path)
    return (
        Constraints(**{k: c[k] for k in CONSTRAINT_KEYS}),
        Assumptions(**{k: c[k] for k in ASSUMPTION_KEYS}),
    )
