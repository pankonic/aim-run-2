"""Ring heater: heater-metal arc above a ring, straight leads, via arrays, line-level probe pads with openings."""

import math

import gdsfactory as gf
import klayout.db as kdb

from layout import defaults
from layout.constraints import (
    Assumptions,
    Constraints,
    effective_curve_edge,
    get_assumptions,
    get_constraints,
)
from layout.measure import rect, region_distance

LEAD_DIRECTIONS = (
    "up",
    "down",
)  # facets are on the left and right edges only: pads go to the top or bottom
FEWEST = 1  # smallest array count
END_POINT = 1  # an arc of n segments has n + 1 points
DIGITS = 4  # metadata rounding
SLACK_STEPS = 4  # snapping slack of a computed offset, in unit steps


def array_span(count, pitch, size, margin):
    return (count - 1) * pitch + size + 2 * margin


def array_offset(i, count, pitch):
    return (i - (count - 1) / 2) * pitch


def _inset(size, enclosure, extra):
    return size - 2 * (enclosure + extra)


def _opening_geometry(
    radius: float, pad_pitch: float, max_opening_deg: float
) -> tuple[float, float]:
    """Opening angle (deg) of the arc and terminal separation s, so that s <= pad_pitch."""
    ratio = pad_pitch / (2 * radius)
    o = 2 * math.asin(min(1.0, ratio))
    o = min(math.radians(max_opening_deg), o)
    return math.degrees(o), 2 * radius * math.sin(o / 2)


def _validate(
    rules: Constraints,
    a: Assumptions,
    radius,
    ring_width,
    w,
    ps,
    pp,
    vp,
    via_array,
    pad_clearance,
    lead_direction,
    max_opening_deg,
):
    if lead_direction not in LEAD_DIRECTIONS:
        raise ValueError(f"lead_direction must be one of {LEAD_DIRECTIONS}")
    if radius <= 0 or ring_width <= 0 or pad_clearance < 0:
        raise ValueError("radius and ring_width must be > 0 and pad_clearance >= 0")
    if via_array[0] < FEWEST or via_array[1] < FEWEST:
        raise ValueError("via_array counts must be positive")
    if w < rules.heater_min_width:
        raise ValueError("heater_width is below the heater-metal minimum width")
    if vp < rules.via_size + rules.via_space:
        raise ValueError("via_pitch leaves less than the minimum via spacing")
    if pp - ps < rules.line_min_space:
        raise ValueError("pad_pitch leaves less than the minimum line-level spacing between pads")
    if ps < rules.line_min_width:
        raise ValueError("pad_size is below the line-level minimum width")
    _, s = _opening_geometry(radius, pp, max_opening_deg)
    if s - w < rules.heater_min_space:
        raise ValueError(
            "lead separation at the arc opening is below the heater-metal minimum spacing"
        )
    opening = _inset(ps, rules.opening_in_line, a.opening_margin_extra)
    if opening < rules.opening_min_width or opening * opening < rules.opening_min_area:
        raise ValueError("pad is too small for a pad opening that meets the opening rules")
    patch = array_span(via_array[0], vp, rules.via_size, rules.via_in_metal + a.patch_margin)
    patch_y = array_span(via_array[1], vp, rules.via_size, rules.via_in_metal + a.patch_margin)
    if max(patch, patch_y) > _inset(ps, rules.via_in_line, 0.0):
        raise ValueError("via array does not fit inside the pad")


def _ring_heater_cell(
    c: gf.Component,
    layer_heater: gf.typings.LayerSpec,
    layer_via: gf.typings.LayerSpec,
    layer_line: gf.typings.LayerSpec,
    layer_opening: gf.typings.LayerSpec,
    radius: float,
    width: float,
    pad_size: float,
    pad_pitch: float,
    via_size: float,
    via_pitch: float,
    via_nx: int,
    via_ny: int,
    patch_x: float,
    patch_y: float,
    opening_size: float,
    y_pad: float,
    lead_margin: float,
    lead_direction: str,
    step: float,
    max_opening_deg: float,
) -> gf.Component:
    o_deg, s = _opening_geometry(radius, pad_pitch, max_opening_deg)
    # heater arc: native path arc, rotated so that its ends sit at +-o/2 around the +y axis
    xs = gf.cross_section.cross_section(width=width, layer=layer_heater)
    outer_arc = math.radians(360 - o_deg) * (radius + width / 2)
    npts = math.ceil(outer_arc / step) + END_POINT
    arc = c << gf.path.arc(radius=radius, angle=360 - o_deg, npoints=npts).extrude(xs)
    arc.dmove((0, -radius))
    arc.drotate(180 + o_deg / 2, center=(0, 0))
    x0 = s / 2
    y0 = radius * math.cos(math.radians(o_deg / 2))
    dx = (pad_pitch / 2) - x0
    y1 = y_pad - dx - patch_y / 2 - lead_margin if dx > 0 else y_pad
    for sign in (-1, 1):
        xe = sign * x0
        xp = sign * pad_pitch / 2
        # straight lead up from the arc end (overlaps the arc end slightly to avoid a seam)
        rect(c, layer_heater, xe, (y0 - width + y1) / 2, width, y1 - (y0 - width))
        if dx > 0:  # 45-degree fan-out to the pad pitch, then straight up to the pad
            c.add_polygon(
                [
                    (xe - width / 2, y1),
                    (xe + width / 2, y1),
                    (xp + width / 2, y1 + dx),
                    (xp - width / 2, y1 + dx),
                ],
                layer=layer_heater,
            )
            rect(c, layer_heater, xp, (y1 + dx + y_pad) / 2, width, y_pad - (y1 + dx))
        # contact patch with the via array, line-level pad, pad opening
        rect(c, layer_heater, xp, y_pad, patch_x, patch_y)
        for ix in range(via_nx):
            for iy in range(via_ny):
                vx = xp + array_offset(ix, via_nx, via_pitch)
                vy = y_pad + array_offset(iy, via_ny, via_pitch)
                rect(c, layer_via, vx, vy, via_size, via_size)
        rect(c, layer_line, xp, y_pad, pad_size, pad_size)
        rect(c, layer_opening, xp, y_pad, opening_size, opening_size)
        c.add_port(
            name="e1" if sign < 0 else "e2",
            center=(xp, y_pad + pad_size / 2),
            width=pad_size,
            orientation=90,
            layer=layer_line,
            port_type="electrical",
        )
    c.flatten()  # arc instance is rotated about the ring centre: snap it to the grid
    if lead_direction == "down":
        c.dmirror_y()
    arc_len = radius * math.radians(360 - o_deg)
    lead_len = (y1 - y0) + ((dx * math.sqrt(2) + (y_pad - y1 - dx)) if dx > 0 else (y_pad - y1))
    c.info["heater_squares"] = round((arc_len + 2 * lead_len) / width, DIGITS)
    c.info["assumed"] = (
        "pad size, pad pitch, heater width, via pitch, margins, clearance (not foundry values)"
    )
    c.info["arc_opening_deg"] = round(o_deg, DIGITS)
    c.info["lead_direction"] = lead_direction
    return c


@gf.cell
def ring_heater(
    layers: dict = defaults.RING_HEATER["layers"],
    radius: float = defaults.RING_HEATER["radius"],
    ring_width: float = defaults.RING_HEATER["ring_width"],
    *,
    lead_direction: str = defaults.RING_HEATER["lead_direction"],
    via_array: tuple[int, int] = defaults.RING_HEATER["via_array"],
    pad_clearance: float = defaults.RING_HEATER["pad_clearance"],
    lead_margin: float = defaults.RING_HEATER["lead_margin"],
    pad_standoff: float = defaults.RING_HEATER["pad_standoff"],
    max_opening_deg: float = defaults.RING_HEATER["max_opening_deg"],
    heater_width: float | None = None,
    pad_size: float | None = None,
    pad_pitch: float | None = None,
    heater_offset: float = defaults.RING_HEATER["heater_offset"],
    constraints: Constraints | None = None,
    assumptions: Assumptions | None = None,
) -> gf.Component:
    """Two-terminal heater over a ring of centerline `radius` and width `ring_width`.

    `layers` maps 'heater', 'via', 'line', 'opening' to layer specs. The heater arc is open on the lead side; both leads run straight
    up (or down), fan out at 45 degrees if the arc opening is narrower than the pad pitch, and end in via arrays under line-level pads
    with an opening. Ports e1 (left) and e2 (right) sit on the pad edges. Pad size, pitch, heater width, via pitch, margins and
    clearance are ASSUMED values (recorded in metadata); constraints and assumptions come from the active PDK unless overridden. Constraint values are checked here, not stored in the cached cell.
    `heater_offset` moves the heater arc radially INWARD from the ring centreline (default 0, geometry unchanged); use it to keep two
    neighbouring heaters apart. The heater is then not centred on the ring (efficiency effect assumed, unquantified).
    The caller must keep the lead side away from buses and other rings and inside the die keep-outs.
    """
    rules = get_constraints(constraints)
    assumed = get_assumptions(assumptions)
    w = heater_width if heater_width is not None else assumed.heater_width
    ps = pad_size if pad_size is not None else assumed.pad_size
    pp = pad_pitch if pad_pitch is not None else assumed.pad_pitch
    vp = assumed.via_pitch
    if heater_offset < 0 or heater_offset + w / 2 >= radius:
        raise ValueError(
            "heater_offset must be >= 0 and keep the heater arc inside the ring centre"
        )
    _validate(
        rules,
        assumed,
        radius - heater_offset,
        ring_width,
        w,
        ps,
        pp,
        vp,
        via_array,
        pad_clearance,
        lead_direction,
        max_opening_deg,
    )
    patch_x = array_span(
        via_array[0], vp, rules.via_size, rules.via_in_metal + assumed.patch_margin
    )
    patch_y = array_span(
        via_array[1], vp, rules.via_size, rules.via_in_metal + assumed.patch_margin
    )
    opening = _inset(ps, rules.opening_in_line, assumed.opening_margin_extra)
    rh = radius - heater_offset  # heater arc radius
    o_deg, s = _opening_geometry(rh, pp, max_opening_deg)
    y0 = rh * math.cos(math.radians(o_deg / 2))
    dx = pp / 2 - s / 2
    y_pad = max(
        radius + ring_width / 2 + pad_clearance + ps / 2, y0 + dx + patch_y / 2 + pad_standoff
    )
    comp = _ring_heater_cell(
        gf.Component(),
        layers["heater"], layers["via"], layers["line"], layers["opening"], rh, w, ps, pp,
        rules.via_size, vp, via_array[0], via_array[1], patch_x, patch_y, opening, y_pad, lead_margin, lead_direction, effective_curve_edge(constraints), max_opening_deg,
    )  # fmt: skip
    return comp


def heater_offsets(
    radii: tuple[float, float],
    ring_widths: tuple[float, float],
    gap: float,
    heater_width: float,
    *,
    constraints: Constraints | None = None,
) -> tuple[float, float]:
    """Least inward `heater_offset` of two heaters over rings that touch at an edge-to-edge `gap` (ring-ring tangent geometry).

    The heater arcs sit `gap + (w_a + w_b) / 2 - heater_width` apart with no offset; the offsets (shared evenly, the smaller ring
    taking what it can carry) raise that to the heater-metal minimum space of the active constraints plus SLACK_STEPS grid steps.
    Raises ValueError when no offset keeps the heaters inside their rings.
    """
    rules = get_constraints(constraints)
    slack = SLACK_STEPS * gf.kcl.dbu
    arc_space = gap + (ring_widths[0] + ring_widths[1]) / 2 - heater_width
    need = max(0.0, rules.heater_min_space + slack - arc_space)
    cap = [r - heater_width / 2 - slack for r in radii]
    small, large = (0, 1) if cap[0] <= cap[1] else (1, 0)
    out = [0.0, 0.0]
    out[small] = max(0.0, min(need / 2, cap[small]))
    out[large] = need - out[small]
    if out[large] > cap[large]:
        raise ValueError("no heater offset can keep the two heaters apart at this ring-ring gap")
    return out[0], out[1]


def heater_distance(a: kdb.Region, b: kdb.Region) -> float:
    """Edge-to-edge distance (um) between two heater-metal regions, measured on the polygons."""
    return region_distance(a, b)
