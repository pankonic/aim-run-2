"""Named cross-sections (waveguide, heater, metal, pad), registered with GDSFactory's @xsection decorator."""

from collections.abc import Callable
from functools import partial

import gdsfactory as gf
from gdsfactory.cross_section import xsection


def build_cross_sections(
    layers: dict[str, tuple[int, int]],
    wg_width: float,
    heater_width: float,
    pad_size: float,
    wg_radius: float,
) -> dict[str, Callable]:
    """Cross-section factories keyed by name. `layers` maps the generic names WG, HEATER, PAD to (layer, datatype).

    Widths come from the caller (the PDK constants), never from literals here. A private container keeps the registrations out of
    GDSFactory's global cross-section table.
    """
    container: dict[str, Callable] = {}
    register = partial(xsection, xs_container=container, xs_default_mapping={})
    xs = gf.cross_section.cross_section

    @register
    def waveguide(width: float = wg_width, radius: float = wg_radius):
        return xs(width=width, layer=layers["WG"], radius=radius)

    @register
    def heater(width: float = heater_width):
        return xs(
            width=width,
            layer=layers["HEATER"],
            port_names=("e1", "e2"),
            port_types=("electrical", "electrical"),
        )

    @register
    def metal(width: float = heater_width):
        return xs(
            width=width,
            layer=layers["PAD"],
            port_names=("e1", "e2"),
            port_types=("electrical", "electrical"),
        )

    @register
    def pad(width: float = pad_size):
        return xs(
            width=width,
            layer=layers["PAD"],
            port_names=("e1", "e2"),
            port_types=("electrical", "electrical"),
        )

    return container
