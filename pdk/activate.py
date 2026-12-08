"""Build and activate a GDSFactory PDK whose layers come from the local foundry .lyp (run time only)."""

from functools import partial

import gdsfactory as gf
from gdsfactory.technology import LayerMap

from pdk.layers import find_lyp, load_layer_map

NAME = "aim_thick_sin"


def make_layer_map(mapping: dict[str, tuple[int, int]]):
    """A LayerMap enum built from {name: (layer, datatype)}."""
    return LayerMap("AIMLayers", dict(mapping))


def activate_pdk(
    mapping: dict[str, tuple[int, int]],
    wg_layer: str = "ZNAM",
    wg_width: float = 1.8,
    metal_layers: dict[str, str] | None = None,
    name: str = NAME,
) -> gf.Pdk:
    """Create and activate the PDK. `mapping` may be real (from load_layer_map) or fake (tests)."""
    metal_layers = metal_layers or {"heater": "HMAM", "line": "HLAM"}
    layers = make_layer_map(mapping)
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
            width=2.0,
            layer=tuple(mapping[layer_name]),
            port_names=("e1", "e2"),
            port_types=("electrical", "electrical"),
        )
    pdk = gf.Pdk(name=name, cross_sections=xs, layers=layers)
    pdk.activate()
    return pdk


def activate_from_local(pdk_root: str, **kwargs) -> gf.Pdk:
    return activate_pdk(load_layer_map(find_lyp(pdk_root)), **kwargs)
