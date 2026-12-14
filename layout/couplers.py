"""Couplers: inverse-taper edge coupler (tip in the dicing band) and the pulley bus coupler."""

import math

import gdsfactory as gf
import klayout.db as kdb
import numpy as np

from layout import defaults
from layout.constraints import (
    Assumptions,
    Constraints,
    effective_curve_edge,
    get_assumptions,
    get_constraints,
)

SIDES = ("left", "right")


def _validate(
    rules: Constraints,
    tip_width: float,
    length: float,
    bus_width: float,
    access_length: float,
    facet_overlap: float,
    dicing_margin: float,
    side: str,
):
    if side not in SIDES:
        raise ValueError(
            f"side must be one of {SIDES} (facets are on the left and right edges only)"
        )
    if length <= 0 or access_length < 0:
        raise ValueError("length must be > 0 and access_length >= 0")
    if tip_width < rules.wg_min_width:
        raise ValueError("tip_width is below the waveguide minimum width")
    if bus_width < tip_width:
        raise ValueError("bus_width must be >= tip_width")
    lo, hi = rules.dicing_overlap_min + dicing_margin, rules.dicing_overlap_max - dicing_margin
    if not lo <= facet_overlap <= hi:
        raise ValueError("facet_overlap is outside the permitted dicing-band overlap minus margin")
    if length <= facet_overlap:
        raise ValueError("length must exceed facet_overlap so the taper reaches the die interior")


def _edge_coupler_cell(
    c: gf.Component,
    layer: gf.typings.LayerSpec,
    tip_width: float,
    length: float,
    bus_width: float,
    access_length: float,
    facet_overlap: float,
    side: str,
    label: str,
    label_layer: gf.typings.LayerSpec | None,
    label_offset: float,
    text_pixel: float,
    text_offset: float,
    text_start: float,
) -> gf.Component:
    xs_tip = gf.cross_section.cross_section(width=tip_width, layer=layer)
    xs_bus = gf.cross_section.cross_section(width=bus_width, layer=layer)
    taper = c << gf.components.taper(
        length=length, width1=tip_width, width2=bus_width, cross_section=xs_tip
    )
    taper.dmove((-facet_overlap, 0))
    end = taper.ports["o2"]
    if access_length > 0:
        acc = c << gf.components.straight(length=access_length, cross_section=xs_bus)
        acc.connect("o1", end)
        end = acc.ports["o2"]
    c.add_port(name="o1", port=end)
    if label and label_layer is not None:
        # label sits just inside the die, beside the taper, at the facet end (before mirroring)
        c.add_label(label, position=(facet_overlap * 0, label_offset), layer=label_layer)
    if side == "right":
        c.dmirror_x()
    if label and text_pixel > 0:
        text = gf.components.text_rectangular(text=label, size=text_pixel, layer=layer)
        box = text.dbbox()
        x0 = text_start if side == "left" else -text_start - box.width()
        ref = c << text
        ref.dmove((x0 - box.left, text_offset - box.bottom))
        c.info["text_box"] = (x0, text_offset, x0 + box.width(), text_offset + box.height())
    c.info["tip_width"] = tip_width
    c.info["length"] = length
    c.info["bus_width"] = bus_width
    c.info["facet_overlap"] = facet_overlap
    c.info["side"] = side
    c.info["label"] = label
    c.info["assumed"] = "linear taper profile; facet_overlap chosen inside band minus margin"
    return c


@gf.cell
def edge_coupler(
    layer: gf.typings.LayerSpec = "WG",
    *,
    tip_width: float = defaults.EDGE_COUPLER["tip_width"],
    length: float = defaults.EDGE_COUPLER["length"],
    bus_width: float = defaults.EDGE_COUPLER["bus_width"],
    access_length: float = defaults.EDGE_COUPLER["access_length"],
    label_offset: float = defaults.EDGE_COUPLER["label_offset"],
    text_pixel: float = defaults.EDGE_COUPLER["text_pixel"],
    text_offset: float = defaults.EDGE_COUPLER["text_offset"],
    text_start: float = defaults.EDGE_COUPLER["text_start"],
    facet_overlap: float | None = None,
    dicing_margin: float | None = None,
    side: str = "left",
    label: str = "",
    label_layer: gf.typings.LayerSpec | None = None,
    constraints: Constraints | None = None,
    assumptions: Assumptions | None = None,
) -> gf.Component:
    """Inverse taper. Local origin is the die edge (inner edge of the dicing band); the tip sits
    `facet_overlap` outside it. `label` (any string, such as a row, device and bus tag) is drawn as a text label on `label_layer`
    at the die edge, `label_offset` above the axis, and also as printed polygon text (`text_pixel` per pixel, five pixels high) `text_offset` above the axis
    and `text_start` from the die edge, on the coupler's layer; `text_pixel` 0 turns the printed text off. side='left' runs toward +x, 'right' is mirrored. Port 'o1' is the bus end.

    `facet_overlap` and `dicing_margin` default to the active PDK's assumptions. Constraints come from the active PDK unless
    overridden. Linear taper (assumed). No loss or coupling-efficiency claim. Constraint values are checked here and
    are deliberately not part of the cached cell parameters (they would leak into cell names).
    """
    rules = get_constraints(constraints)
    assumed = get_assumptions(assumptions)
    overlap = assumed.facet_overlap if facet_overlap is None else facet_overlap
    margin = assumed.dicing_overlap_margin if dicing_margin is None else dicing_margin
    _validate(rules, tip_width, length, bus_width, access_length, overlap, margin, side)
    if label and label_layer is None and text_pixel <= 0:
        raise ValueError(
            "a label needs a label_layer (text record) or printed text (text_pixel > 0)"
        )
    return _edge_coupler_cell(
        gf.Component(),
        layer,
        tip_width,
        length,
        bus_width,
        access_length,
        overlap,
        side,
        label,
        label_layer,
        label_offset,
        text_pixel,
        text_offset,
        text_start,
    )


GRID_TOLERANCE = 3  # grid steps of slack when comparing distances after snapping
MIN_POINTS = 8  # fewest points on a curved section
END_POINT = 1  # an arc of n segments has n + 1 points
BEND_P = 0.5  # share of the transition bend that is an Euler spiral (gdsfactory default)
PROBE_POINTS = 400  # points of the throw-away bend used to measure its length


def ramp(distance, length):
    """1 at the start of a taper, falling linearly to 0 at `length` from it (array in, array out; length 0 gives 0 everywhere)."""
    return np.clip(1 - distance / (length or 1), 0, 1)


def _pulley_cell(
    c: gf.Component,
    outer: float,
    bus_width: float,
    gap: float,
    coupling_angle: float,
    bend_radius: float,
    wg_length: float,
    step: float,
    layer: gf.typings.LayerSpec,
    access_width: float | None = None,
    taper_length: float | None = None,
) -> gf.Component:
    """Wrap arc concentric with the ring plus Euler transitions to horizontal tails; ring centre at the origin.

    With `access_width` (different from `bus_width`) the tails have that width at their ends and taper linearly over `taper_length`
    to `bus_width`, which the transitions and the wrap keep.
    """
    wrap_radius = outer + gap + bus_width / 2
    half = coupling_angle / 2
    tapered = access_width is not None and access_width != bus_width

    def points(length: float, radius: float) -> int:
        outer_scale = (radius + bus_width / 2) / radius
        return max(MIN_POINTS, math.ceil(length * outer_scale / step) + END_POINT)

    probe = gf.path.euler(radius=bend_radius, angle=half, p=BEND_P, npoints=PROBE_POINTS)
    bend_points = points(probe.length(), bend_radius)

    def bend() -> gf.Path:
        return gf.path.euler(radius=bend_radius, angle=half, p=BEND_P, npoints=bend_points)

    # the wrap arc turns clockwise, so its centre lies to the right of the heading at the end of the first bend
    end_x, end_y = bend().points[-1]
    heading = math.radians(bend().end_angle)
    centre_x = end_x + wrap_radius * math.sin(heading)
    centre_y = end_y - wrap_radius * math.cos(heading)
    lead = wg_length - centre_x
    if lead < 0:
        raise ValueError("wg_length is too short for the wrap and the transition bends")
    arc = gf.path.arc(
        radius=wrap_radius,
        angle=-coupling_angle,
        npoints=points(wrap_radius * math.radians(coupling_angle), wrap_radius),
    )
    path = bend() + arc + bend()
    if tapered:
        if not taper_length or lead < taper_length:
            raise ValueError("wg_length is too short for the taper of the bus width")

        def tail() -> gf.Path:  # the taper first, then the rest of the tail at the bus width
            return gf.path.straight(length=taper_length, npoints=2) + gf.path.straight(
                length=lead - taper_length, npoints=2
            )

        path = tail() + path + tail()
        total, ends = path.length(), taper_length

        def width(t):  # t: position along the path as a fraction of its length (array)
            s = np.minimum(t, 1 - t) * total  # distance from the nearer end
            return bus_width + (access_width - bus_width) * ramp(s, ends)

        xs = gf.cross_section.cross_section(width=width, layer=layer)
    else:
        xs = gf.cross_section.cross_section(width=bus_width, layer=layer)
        if lead > 0:
            straight = gf.path.straight(length=lead, npoints=2)
            path = straight + path + gf.path.straight(length=lead, npoints=2)
    path.move((-wg_length, -centre_y))
    ref = c << path.extrude(xs)
    c.add_ports(ref.ports)
    c.flatten()
    return c


@gf.cell
def pulley_coupler(
    radius: float = defaults.PULLEY_COUPLER["radius"],
    ring_width: float = defaults.PULLEY_COUPLER["ring_width"],
    bus_width: float = defaults.PULLEY_COUPLER["bus_width"],
    gap: float = defaults.PULLEY_COUPLER["gap"],
    coupling_angle: float = defaults.PULLEY_COUPLER["coupling_angle"],
    wg_length: float = defaults.PULLEY_COUPLER["wg_length"],
    bend_radius: float = defaults.PULLEY_COUPLER["bend_radius"],
    layer: gf.typings.LayerSpec = "WG",
    *,
    access_width: float | None = None,
    taper_length: float = defaults.PULLEY_COUPLER["taper_length"],
    constraints: Constraints | None = None,
) -> gf.Component:
    """Bus waveguide that wraps a ring over `coupling_angle` degrees at an edge-to-edge `gap` (a pulley coupler).

    Ring centre at the origin, `radius` the ring CENTRELINE radius. The bus runs horizontally from `o1` (x = -wg_length) to `o2`
    (x = +wg_length), rises through Euler transitions of minimum radius `bend_radius` and follows the ring concentrically over the wrap
    angle. Curved sections get enough points that no chord exceeds the curve edge limit of the active PDK.
    `access_width`: width of the tails at their ends when it differs from `bus_width` (the bus inside the wrap); the width changes
    linearly over `taper_length` at each end of the bus, outside the transitions and the wrap.

    Native check (recorded): gdsfactory 9.51's `coupler_pulley` was tried first. Its Bezier tails stay outside the ring only when the
    half length is about 3.4 times the ring radius (compact tails run through the ring), so this helper builds the path from gdsfactory's
    own path parts (straight, Euler, arc) instead. The edge-to-edge gap is checked on the polygons.
    """
    rules = get_constraints(constraints)
    if min(radius, ring_width, bus_width, gap, wg_length, bend_radius) <= 0:
        raise ValueError("radius, widths, gap and lengths must be positive")
    if bus_width < rules.wg_min_width or ring_width < rules.wg_min_width:
        raise ValueError("a width is below the waveguide minimum width")
    if access_width is not None and (access_width < rules.wg_min_width or taper_length <= 0):
        raise ValueError(
            "access_width is below the waveguide minimum width or taper_length is not positive"
        )
    if gap < rules.wg_min_space:
        raise ValueError("gap is below the waveguide minimum space")
    if not 0 < coupling_angle < 180:
        raise ValueError("coupling_angle must be between 0 and 180 degrees")
    outer = radius + ring_width / 2
    comp = _pulley_cell(
        gf.Component(),
        outer,
        bus_width,
        gap,
        coupling_angle,
        bend_radius,
        wg_length,
        effective_curve_edge(constraints),
        layer,
        access_width,
        taper_length,
    )
    # every vertex must keep the ring clearance: closer than outer + gap means an overlap or a too small gap
    nearest = min(
        math.hypot(p.x, p.y) * gf.kcl.dbu
        for poly in kdb.Region(comp.begin_shapes_rec(gf.get_layer(layer))).each()
        for p in poly.each_point_hull()
    )
    if nearest < outer + gap - GRID_TOLERANCE * gf.kcl.dbu:
        raise ValueError("the bus enters the ring clearance: increase wg_length or bend_radius")
    comp.info["kind"] = "pulley"
    comp.info["gap"] = gap
    comp.info["coupling_angle"] = coupling_angle
    comp.info["wrap_radius"] = outer + gap + bus_width / 2
    if access_width is not None and access_width != bus_width:
        comp.info["access_width"] = access_width
        comp.info["taper_length"] = taper_length
    return comp
