"""Registry of the layout/ factories, so gf.get_component("<name>") builds them with default arguments."""

from collections.abc import Callable
from functools import partial

import gdsfactory as gf
from gdsfactory.get_factories import get_cells

from layout.couplers import edge_coupler
from layout.heaters import ring_heater
from layout.resonator import create_resonator

HEATER_LAYERS = {"heater": "HEATER", "via": "VIA", "line": "PAD", "opening": "PAD_OPEN"}
DEFAULT_RADIUS = 150.0  # assumed value: radius of the registry's default ring
DEFAULT_RING_WIDTH = 1.8  # published width (Helgason Methods)


def build_cells() -> dict[str, Callable]:
    """GDSFactory's native components (routing needs bends, straights, tapers) plus this project's factories.

    Devices join in M04 and M05. The project's entries override native ones of the same name.
    """
    native = get_cells([gf.components])
    return native | {
        "resonator": partial(
            create_resonator, kind="ring", radius=DEFAULT_RADIUS, width=DEFAULT_RING_WIDTH
        ),
        "edge_coupler": partial(edge_coupler, layer="WG"),
        "ring_heater": partial(
            ring_heater, layers=HEATER_LAYERS, radius=DEFAULT_RADIUS, ring_width=DEFAULT_RING_WIDTH
        ),
    }
