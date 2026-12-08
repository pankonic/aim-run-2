"""AIM thick-SiN PDK package, laid out like gdsfactory's gpdk: get_pdk() builds and caches the Pdk, activate_pdk() activates it.

The layer map is read from the local foundry files at run time and the constraints from an ignored local TOML; nothing from the
foundry is stored in this repository.
"""

from functools import cache

import gdsfactory as gf

from aim_run2_pdk.cells import build_cells
from aim_run2_pdk.config import load_config
from aim_run2_pdk.cross_section import build_cross_sections
from aim_run2_pdk.layer_map import find_lyp, load_layer_map, make_layer_map
from aim_run2_pdk.tech import (
    CONNECTIVITY,
    layer_transitions,
    load_layout_constraints,
    routing_strategies,
)
from layout.constraints import LayoutConstraints

NAME = "aim_run2_pdk"
VERSION = "0.1.0"
WG_WIDTH = 1.8  # published width (Helgason Methods); replaced after the 750 nm solver runs
WG_BEND_RADIUS = 100.0  # assumed value: nominal bend radius recorded on the waveguide cross-section

__all__ = ["PDK", "activate_pdk", "build_pdk", "get_pdk"]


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
    try:
        changed = gf.get_active_pdk().name != pdk.name
    except ValueError:  # no PDK active yet
        changed = False
    if changed:
        gf.clear_cache()  # Pdk.activate() keeps cells built under the previous PDK; they would be stale
    pdk.activate()
    return pdk


def __getattr__(name: str):
    """`PDK` is built on first access (like gdsfactory's gpdk), so importing the package never needs the local files."""
    if name == "PDK":
        try:
            return get_pdk()
        except (RuntimeError, FileNotFoundError) as err:
            raise RuntimeError(
                "aim_run2_pdk.PDK needs the local setup: set AIM_PDK_ROOT (environment or config.local.toml) "
                f"and provide .local/rules.local.toml. Original error: {err}"
            ) from err
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
