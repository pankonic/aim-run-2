"""AIM thick-SiN PDK package, laid out like gdsfactory's gpdk: get_pdk() builds and caches the Pdk, activate_pdk() activates it.

The layer map is read from the local foundry files at run time and the constraints from an ignored local TOML; nothing from the
foundry is stored in this repository.
"""

from functools import cache

import gdsfactory as gf

from layout.constraints import LayoutConstraints
from pdk.cells import build_cells
from pdk.config import load_config
from pdk.cross_section import build_cross_sections
from pdk.layer_map import find_lyp, load_layer_map, make_layer_map
from pdk.tech import CONNECTIVITY, layer_transitions, load_layout_constraints, routing_strategies

NAME = "aim_thick_sin"
VERSION = "0.1.0"
WG_WIDTH = 1.8  # published width (Helgason Methods); replaced after the 750 nm solver runs
WG_BEND_RADIUS = 100.0  # assumed value: nominal bend radius recorded on the waveguide cross-section

__all__ = ["activate_pdk", "build_pdk", "get_pdk"]


def build_pdk(
    mapping: dict[str, tuple[int, int]],
    constants: LayoutConstraints | None = None,
    name: str = NAME,
    aliases: dict[str, str] | None = None,
    wg_width: float = WG_WIDTH,
) -> gf.Pdk:
    """Build (not activate) the Pdk from a {level name: (layer, datatype)} mapping; `mapping` may be fake in tests."""
    consts = constants or LayoutConstraints()
    layers = make_layer_map(mapping, aliases)
    pairs = {
        n: tuple(getattr(layers, n)) for n in ("WG", "HEATER", "VIA", "PAD") if hasattr(layers, n)
    }
    heater_width = wg_width if consts.heater_width != consts.heater_width else consts.heater_width
    pad_size = wg_width if consts.pad_size != consts.pad_size else consts.pad_size
    return gf.Pdk(
        name=name,
        version=VERSION,
        layers=layers,
        cross_sections=build_cross_sections(
            pairs, wg_width, heater_width, pad_size, WG_BEND_RADIUS
        ),
        cells=build_cells(),
        constants=consts,
        connectivity=CONNECTIVITY,
        layer_transitions=layer_transitions(layers),
        routing_strategies=routing_strategies(),
    )


@cache
def get_pdk() -> gf.Pdk:
    """The AIM PDK from the local foundry layer file (AIM_PDK_ROOT) and the local constraints file. Cached."""
    root = load_config().get("AIM_PDK_ROOT")
    if not root:
        raise RuntimeError("AIM_PDK_ROOT is not set (environment or config.local.toml)")
    return build_pdk(load_layer_map(find_lyp(root)), load_layout_constraints())


def activate_pdk() -> gf.Pdk:
    pdk = get_pdk()
    pdk.activate()
    return pdk
