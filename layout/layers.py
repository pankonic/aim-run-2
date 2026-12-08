"""The generic level names every layout factory uses (a contract with the PDK package). Spelled once, here.

A PDK package maps these names to its own layer numbers; `layout/` never sees the numbers except through `levels()`.
"""

import gdsfactory as gf

WG = "WG"
HEATER = "HEATER"
VIA = "VIA"
PAD = "PAD"
PAD_OPEN = "PAD_OPEN"
LABEL = "LABEL"
NAMES = (WG, HEATER, VIA, PAD, PAD_OPEN, LABEL)


def layer_pair(name: str) -> tuple[int, int]:
    """(layer, datatype) of a level name in the active PDK: one spelling per level, so ports and shapes match."""
    info = gf.kcl.get_info(gf.get_layer(name))
    return info.layer, info.datatype


def levels() -> dict[str, tuple[int, int]]:
    """Layer pairs of the active PDK under the keys the factories use (wg, heater, via, line, opening, label)."""
    return {
        "wg": layer_pair(WG),
        "heater": layer_pair(HEATER),
        "via": layer_pair(VIA),
        "line": layer_pair(PAD),
        "opening": layer_pair(PAD_OPEN),
        "label": layer_pair(LABEL),
    }
