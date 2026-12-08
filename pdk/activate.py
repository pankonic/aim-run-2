"""Build and activate a GDSFactory PDK whose layers come from the local foundry .lyp (run time only)."""

import math
from functools import partial

import gdsfactory as gf
from gdsfactory.technology import LayerMap

from layout.constraints import LayoutConstraints
from pdk.layers import find_lyp, load_layer_map

NAME = "aim_thick_sin"
# Generic layer names the layout/ code can use, mapped to this PDK's level names (names only, no numbers).
GENERIC_ALIASES = {
    "WG": "ZNAM",
    "HEATER": "HMAM",
    "VIA": "HVAM",
    "PAD": "HLAM",
    "PAD_OPEN": "PAAM",
    "DICING": "DIAM",
    "LABEL": "Text",
}


def make_layer_map(mapping: dict[str, tuple[int, int]]):
    """A LayerMap enum built from {name: (layer, datatype)}."""
    return LayerMap("AIMLayers", dict(mapping))


def activate_pdk(
    mapping: dict[str, tuple[int, int]],
    wg_layer: str = "ZNAM",
    wg_width: float = 1.8,
    metal_layers: dict[str, str] | None = None,
    name: str = NAME,
    constants: dict | None = None,
    aliases: dict[str, str] | None = None,
) -> gf.Pdk:
    """Create and activate the PDK. `mapping` may be real (from load_layer_map) or fake (tests).

    `constants` (constraints and assumptions for layout/) is stored in the PDK's constants. `aliases` adds generic layer names
    (default: GENERIC_ALIASES entries whose target exists in `mapping`).
    """
    metal_layers = metal_layers or {"heater": "HMAM", "line": "HLAM"}
    aliases = GENERIC_ALIASES if aliases is None else aliases
    full = dict(mapping)
    for generic, target in aliases.items():
        if target in mapping and generic not in full:
            full[generic] = mapping[target]
    layers = make_layer_map(full)
    consts = (
        LayoutConstraints(**constants)
        if isinstance(constants, dict)
        else (constants or LayoutConstraints())
    )
    # metal cross-sections take the assumed heater width; PDKs that do not set it fall back to the waveguide width
    metal_width = wg_width if math.isnan(consts.heater_width) else consts.heater_width
    xs = {
        "wg": partial(
            gf.cross_section.cross_section,
            width=wg_width,
            layer=tuple(mapping[wg_layer]),
            radius=100,
        ),
    }
    for key, layer_name in metal_layers.items():
        xs[key] = partial(
            gf.cross_section.cross_section,
            width=metal_width,
            layer=tuple(mapping[layer_name]),
            port_names=("e1", "e2"),
            port_types=("electrical", "electrical"),
        )
    pdk = gf.Pdk(name=name, cross_sections=xs, layers=layers, constants=consts)
    pdk.activate()
    return pdk


def activate_from_local(pdk_root: str, **kwargs) -> gf.Pdk:
    return activate_pdk(load_layer_map(find_lyp(pdk_root)), **kwargs)
