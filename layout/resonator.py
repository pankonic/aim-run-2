"""Single source of resonator geometry: ring and racetrack. Device modules build every ring through here."""

import math

import gdsfactory as gf
import klayout.db as kdb

from layout import defaults
from layout.constraints import Constraints, effective_curve_edge, get_constraints

KINDS = ("ring", "racetrack", "custom")


def _validate(rules: Constraints, kind: str, radius: float, width: float, straight_length: float):
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {KINDS}")
    if kind == "custom":
        raise NotImplementedError("custom resonators are reserved and not implemented yet")
    if radius <= 0 or width <= 0:
        raise ValueError("radius and width must be positive")
    if width < rules.wg_min_width:
        raise ValueError("width is below the waveguide minimum width")
    if radius <= width / 2:
        raise ValueError("radius must exceed half the width (inner radius would not be positive)")
    if kind == "ring" and straight_length != 0:
        raise ValueError("a ring has no straight section: straight_length must be zero")
    if kind == "racetrack" and straight_length <= 0:
        raise ValueError("a racetrack needs a positive straight_length")


def _resonator_cell(
    c: gf.Component,
    kind: str,
    radius: float,
    width: float,
    straight_length: float,
    layer: gf.typings.LayerSpec,
    step: float,
) -> gf.Component:
    if kind == "ring":
        c << gf.components.ring(radius=radius, width=width, distance_resolution=step, layer=layer)
    else:
        half = straight_length / 2
        # left bend opens to the right, right bend opens to the left (native half rings)
        for x, rot in ((-half, 90), (half, -90)):
            bend = c << gf.components.ring(
                radius=radius, width=width, angle=180, distance_resolution=step, layer=layer
            )
            bend.drotate(rot)
            bend.dmove((x, 0))
        for sign in (-1, 1):
            bar = c << gf.components.rectangle(size=(straight_length, width), layer=layer)
            bar.dmove((-half, sign * radius - width / 2))
        c.flatten()
        idx = gf.get_layer(layer)  # one merged polygon with a hole: closed, no seams
        merged = kdb.Region(c.shapes(idx)).merged()
        c.shapes(idx).clear()
        c.shapes(idx).insert(merged)
    half = straight_length / 2
    outer = radius + width / 2
    c.info["kind"] = kind
    c.info["radius"] = radius
    c.info["straight_length"] = straight_length
    c.info["width"] = width
    c.info["centreline_length"] = 2 * math.pi * radius + 2 * straight_length
    # outer-edge points where point couplers attach (centre-origin frame)
    c.info["anchor_top_outer"] = [0.0, outer]
    c.info["anchor_bottom_outer"] = [0.0, -outer]
    c.info["anchor_left_outer"] = [-(half + outer), 0.0]
    c.info["anchor_right_outer"] = [half + outer, 0.0]
    # concentric pulley couplers follow the bends: centres and centreline radius
    c.info["bend_centre_left"] = [-half, 0.0]
    c.info["bend_centre_right"] = [half, 0.0]
    return c


@gf.cell
def create_resonator(
    kind: str = defaults.RESONATOR["kind"],
    radius: float = defaults.RESONATOR["radius"],
    width: float = defaults.RESONATOR["width"],
    straight_length: float = defaults.RESONATOR["straight_length"],
    layer: gf.typings.LayerSpec = "WG",
    *,
    constraints: Constraints | None = None,
) -> gf.Component:
    """Ring or racetrack resonator centred on the origin (straights along x for a racetrack).

    `radius` is the centreline radius, also the racetrack bend radius (circular bends). `layer` is a layer spec or a layer name of
    the active PDK (default "WG"). Metadata (`info`): kind, radius, straight_length, width, centreline_length, outer-edge anchors
    (top, bottom, left, right) for point couplers placed at an edge-to-edge gap, and the bend centres for concentric pulley couplers.
    Constraints come from the active PDK unless overridden; they are checked here and are not part of the cached cell.
    kind 'custom' is reserved.
    """
    rules = get_constraints(constraints)
    _validate(rules, kind, radius, width, straight_length)
    # the polygon's outer edge is longer than the centreline chord by (radius + half width) / radius
    step = effective_curve_edge(constraints) * radius / (radius + width / 2)
    return _resonator_cell(gf.Component(), kind, radius, width, straight_length, layer, step)
