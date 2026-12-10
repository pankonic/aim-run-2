"""Loader of the design-value files in configs/ (TOML, read with the standard library).

Every value line is `name = value  # source`; the comment says where the value comes from (a test checks that none is missing).
The loader returns plain values: lists become tuples, and the string "pdk" becomes None (the value is read from the active PDK at
run time). A table may say `extends = "other"` to take the entries of a table before it in the same group and change only the ones
it lists.
"""

import tomllib
from pathlib import Path

CONFIGS = Path(__file__).resolve().parent  # the folder of the TOML files
EXTENDS = "extends"
FROM_PDK = "pdk"


def _value(v):
    if isinstance(v, list):
        return tuple(_value(x) for x in v)
    if isinstance(v, dict):
        return {k: _value(x) for k, x in v.items()}
    return None if v == FROM_PDK else v


def _resolve(table: dict) -> dict:
    """Nested dicts with every `extends` resolved: the base entries first, in the base order, with the listed ones replaced."""
    out: dict = {}
    for key, child in table.items():
        if isinstance(child, dict):
            child = _resolve(child)
            if EXTENDS in child:
                base = child.pop(EXTENDS)
                if base not in out:
                    raise ValueError(f"{key}: extends {base!r}, which is not an earlier table")
                child = {**out[base], **child}
        out[key] = child
    return out


def load(name: str) -> dict:
    """The tables of configs/<name>.toml as nested dicts of plain values."""
    return _resolve(_value(tomllib.loads((CONFIGS / f"{name}.toml").read_text(encoding="utf-8"))))
