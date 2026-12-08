"""Registry of the layout/ factories, so gf.get_component("<name>") builds them with default arguments."""

import math
from collections.abc import Callable
from functools import partial

import gdsfactory as gf
from gdsfactory.get_factories import get_cells

from designs import victor_torres as torres_designs
from designs import zhu as zhu_designs
from layout import defaults
from layout.constraints import effective_curve_edge
from layout.couplers import edge_coupler
from layout.heaters import ring_heater
from layout.layers import HEATER, PAD, PAD_OPEN, VIA, WG
from layout.resonator import create_resonator

HEATER_LAYERS = {"heater": HEATER, "via": VIA, "line": PAD, "opening": PAD_OPEN}
END_POINT = 1  # an arc of n segments has n + 1 points


def _curve_points(length: float, half_width: float, radius: float) -> int:
    """Points so that no chord on the outer edge of a curve of this centreline length exceeds the curve limit."""
    outer_scale = (radius + half_width) / radius
    return math.ceil(length * outer_scale / effective_curve_edge()) + END_POINT


def _fine_bend_euler(
    radius=None, angle=90.0, p=0.5, cross_section="waveguide", npoints=None, **kwargs
):
    """gf bend_euler with the point count chosen from the curve edge limit (unless the caller sets npoints)."""
    if npoints is None:
        xs = gf.get_cross_section(cross_section)
        r = radius if radius is not None else xs.radius
        length = gf.path.euler(radius=r, angle=angle, p=p, npoints=2000).length()
        npoints = _curve_points(length, xs.width / 2, r)
    return gf.components.bend_euler(
        radius=radius, angle=angle, p=p, cross_section=cross_section, npoints=npoints, **kwargs
    )


def _fine_bend_circular(radius=None, angle=90.0, cross_section="waveguide", npoints=None, **kwargs):
    if npoints is None:
        xs = gf.get_cross_section(cross_section)
        r = radius if radius is not None else xs.radius
        npoints = _curve_points(r * math.radians(angle), xs.width / 2, r)
    return gf.components.bend_circular(
        radius=radius, angle=angle, cross_section=cross_section, npoints=npoints, **kwargs
    )


def _fine_bend_s(size=(11.0, 1.8), cross_section="waveguide", npoints=None, **kwargs):
    if npoints is None:
        # the S path is longer than its chord; 1.6 x (dx + dy) bounds it for the sine profile used by gdsfactory
        npoints = math.ceil(1.6 * (abs(size[0]) + abs(size[1])) / effective_curve_edge()) + 1
    return gf.components.bend_s(size=size, cross_section=cross_section, npoints=npoints, **kwargs)


def build_cells() -> dict[str, Callable]:
    """GDSFactory's native components (routing needs bends, straights, tapers) plus this project's factories.

    The device entries build from the design scripts' parameter tables when called (so they need the PDK active). The project's entries override native ones of the same name.
    """
    native = get_cells([gf.components])
    fine = {
        "bend_euler": _fine_bend_euler,
        "bend_circular": _fine_bend_circular,
        "bend_s": _fine_bend_s,
    }
    return (
        native
        | fine
        | {
            "resonator": create_resonator,
            "edge_coupler": partial(edge_coupler, layer=WG),
            "ring_heater": partial(
                ring_heater,
                layers=HEATER_LAYERS,
                radius=defaults.RESONATOR["radius"],
                ring_width=defaults.RESONATOR["width"],
            ),
            **{f"zhu_{k}": partial(zhu_designs.build, k) for k in zhu_designs.DEVICES},
            **{
                f"victor_torres_{k}": partial(torres_designs.build, k)
                for k in torres_designs.DEVICES
            },
        }
    )
