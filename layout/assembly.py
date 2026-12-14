"""Steps both device factories share: input checks, straight buses, facet couplers, heaters with leads, post-build checks, metadata."""

import math
from dataclasses import dataclass

import gdsfactory as gf
import klayout.db as kdb
import numpy as np

from layout import defaults
from layout.constraints import Constraints, get_constraints
from layout.couplers import edge_coupler, ramp
from layout.heaters import LEAD_DIRECTIONS, SLACK_STEPS, heater_distance, heater_offsets
from layout.layers import levels
from layout.leads import BusCrossing, heater_with_leads
from layout.measure import MEASURE_STEPS, layer_region, ring_separation_at
from layout.resonator import create_resonator
from layout.settings import BusSettings, CouplerSettings, CrossingSettings, HeaterSettings

DIGITS = 4  # metadata rounding
EXTRA_START = 4.0  # assumed value: first outward move of the lead columns tried when the straight leads fail the measured crossing clearance (um)
EXTRA_LIMIT = 600.0  # assumed value: largest outward move tried (um)
EXTRA_BISECTIONS = 6  # assumed value: bisection steps that refine the least outward move
DECK_ANGLE_LIMIT = 45  # the official deck checks heater-metal space only between edges meeting at less than this angle (degrees)
GROWTH = 2  # the outward move doubles between attempts
OFFSET_NOTE = "efficiency effect of the off-centre heater: assumed, unquantified"


@dataclass(frozen=True)
class RingHeater:
    """Request for one ring heater: the ring (device frame, centreline radius), the side its leads leave and the buses it may cross."""

    tag: str
    enabled: bool
    radius: float
    width: float
    cx: float
    cy: float
    direction: str
    buses: tuple[BusCrossing, ...]


# ------------------------------------------------------------------------------------------------------------------ validation


def validate_inputs(
    rules: Constraints,
    *,
    radii,
    widths,
    gaps,
    bus: BusSettings,
    directions,
    offsets,
) -> None:
    """Checks every factory makes before drawing: finite positive values, rule minima, lead directions, heater offsets."""
    values = [*radii, *widths, *gaps, bus.overhang]
    if any(not (isinstance(v, (int, float)) and math.isfinite(v) and v > 0) for v in values):
        raise ValueError("radii, widths, gaps and bus overhang must be positive and finite")
    if not (
        isinstance(bus.headroom, (int, float)) and math.isfinite(bus.headroom) and bus.headroom >= 0
    ):
        raise ValueError(
            "bus headroom must be finite and not negative (0: only the minimum space applies)"
        )
    if min(widths) < rules.wg_min_width:
        raise ValueError("a width is below the waveguide minimum width")
    if min(gaps) < rules.wg_min_space:
        raise ValueError("a gap is below the waveguide minimum space")
    if any(d not in LEAD_DIRECTIONS for d in directions):
        raise ValueError(f"heater lead directions must be one of {LEAD_DIRECTIONS}")
    if offsets is not None and (
        len(offsets) != 2 or any(not (math.isfinite(o) and o >= 0) for o in offsets)
    ):
        raise ValueError("heater_offsets must be two numbers, both finite and >= 0")


def contact_offset(outer_a: float, outer_b: float, gap: float, dy: float, what: str) -> float:
    """Horizontal offset dx > 0 of a ring that touches another at an edge-to-edge `gap` with a height difference `dy`.

    The gap fixes the centre distance d = outer_a + outer_b + gap, the height fixes dy, and dx = +sqrt(d^2 - dy^2).
    Raises ValueError when d < |dy| (no placement), naming `what` in the message.
    """
    d = outer_a + outer_b + gap
    if d < abs(dy):
        raise ValueError(f"no placement: the centre distance is shorter than {what}")
    return math.sqrt(d * d - dy * dy)


# --------------------------------------------------------------------------------------------------------------------- buses


def straight_bus(
    c: gf.Component,
    x0: float,
    x1: float,
    y: float,
    width: float,
    layer,
    *,
    end_left: float | None = None,
    end_right: float | None = None,
    taper: float | None = None,
) -> tuple[float, float]:
    """Horizontal straight waveguide from x0 to x1 at height y (both ends on the grid); returns the snapped (x0, x1).

    `end_left` / `end_right`: width at that end, reached linearly over `taper` from the bus width (None: no taper)."""
    dbu = gf.kcl.dbu
    x0, x1 = round(x0 / dbu) * dbu, round(x1 / dbu) * dbu
    if x1 - x0 <= 0:
        raise ValueError("the device is too short for its bus")
    left = width if end_left is None else end_left
    right = width if end_right is None else end_right
    if (left == width and right == width) or not taper:
        xs = gf.cross_section.cross_section(width=width, layer=layer)
        (c << gf.components.straight(length=round(x1 - x0, DIGITS), cross_section=xs)).dmove(
            (x0, y)
        )
        return x0, x1
    length = round(x1 - x0, DIGITS)
    t_left = taper if left != width else 0  # a tapered end needs `taper` of bus; an untouched end none
    t_right = taper if right != width else 0
    if length < t_left + t_right:
        raise ValueError("the bus is shorter than its end tapers")
    pieces = [(t_left, 0), (length - t_left - t_right, 1), (t_right, 2)]
    path = None
    for piece, _ in pieces:
        if piece > 0:
            seg = gf.path.straight(length=piece, npoints=2)
            path = seg if path is None else path + seg

    def profile(t):  # linear width at the tapered ends, the bus width between
        s = t * length
        w_left = width + (left - width) * ramp(s, t_left)
        w_right = width + (right - width) * ramp(length - s, t_right)
        return np.where(s < t_left, w_left, np.where(s > length - t_right, w_right, width))

    xs = gf.cross_section.cross_section(width=profile, layer=layer)
    (c << path.extrude(xs)).dmove((x0, y))
    return x0, x1


def waveguide_parts(c: gf.Component) -> tuple[list[kdb.Polygon], list[kdb.Polygon]]:
    """(rings, buses) of the waveguide level: polygons with a hole are rings, buses are sorted by height."""
    dbu = c.kcl.dbu
    limit = defaults.EDGE_COUPLER["text_piece_max"] / dbu
    polys = [
        p
        for p in layer_region(c, levels()["wg"]).each()
        if max(p.bbox().width(), p.bbox().height())
        > limit  # printed label characters are small pieces
    ]
    rings = [p for p in polys if p.holes() > 0]
    buses = sorted((p for p in polys if p.holes() == 0), key=lambda p: p.bbox().center().y)
    return rings, buses


def attach_facets(
    c: gf.Component, ends, coupler: CouplerSettings, label_prefix: str, couplers: bool
) -> dict[str, float]:
    """Facet coupler (or just a port) at every bus end; ends are (bus, side, x, y, width). Returns the y of each optical port.

    Ports are o_L_<bus> and o_R_<bus>; with couplers they sit at the taper tips, otherwise at the bus ends. `label_prefix` + bus
    is written beside each coupler.
    """
    lv = levels()
    port_y = {}
    for bus, side, x, y, width in ends:
        name = f"o_{'L' if side == 'left' else 'R'}_{bus}"
        orient = 180 if side == "left" else 0
        port_y[name] = round(y, DIGITS)
        if not couplers:
            c.add_port(
                name=name,
                center=(x, y),
                width=width,
                orientation=orient,
                layer=lv["wg"],
                port_type="optical",
            )
            continue
        text = f"{label_prefix}{bus}" if label_prefix else ""
        ec = edge_coupler(
            layer=lv["wg"], tip_width=coupler.tip_width, length=coupler.length, bus_width=width,
            access_length=coupler.access_length, facet_overlap=coupler.facet_overlap,
            dicing_margin=coupler.dicing_margin, side=side, label=text,
            label_layer=lv["label"] if text else None, label_offset=coupler.label_offset,
        )  # fmt: skip
        reach = ec.ports["o1"].dcenter[0]  # negative for the mirrored right coupler
        (c << ec).dmove((x - reach, y))
        tip = (
            x - reach - coupler.facet_overlap
            if side == "left"
            else x - reach + coupler.facet_overlap
        )
        c.add_port(
            name=name,
            center=(tip, y),
            width=coupler.tip_width,
            orientation=orient,
            layer=lv["wg"],
            port_type="optical",
        )
    return port_y


# ------------------------------------------------------------------------------------------------------------------- heaters


def place_heaters(
    c: gf.Component,
    rings: list[RingHeater],
    heater: HeaterSettings,
    crossing: CrossingSettings,
    *,
    ring_gap: float,
    offsets,
    fan_out: bool,
):
    """Heaters over the enabled rings, with bridged leads where a bus lies beyond the ring on the lead side.

    `offsets` are the inward heater offsets (one per ring, in `rings` order) or None to compute them from the active constraints
    when both rings carry a heater (`ring_gap`: their edge-to-edge gap). Ports e_<tag>_1 and e_<tag>_2 are added.
    Returns (heater regions by tag, crossings, offsets by tag, whether the offsets were given, lead-to-arc squares ratio by tag).
    """
    lv = levels()
    layers = {k: lv[k] for k in ("heater", "via", "line", "opening")}
    on = [r for r in rings if r.enabled]
    given = offsets is not None
    if given:
        offs = {r.tag: o for r, o in zip(rings, offsets, strict=True)}
    elif len(on) == 2:
        offs = dict(zip((r.tag for r in on), heater_offsets((on[0].radius, on[1].radius), (on[0].width, on[1].width), ring_gap, heater.heater_width), strict=True))  # fmt: skip
    else:
        offs = {}
    regions, crossings, used, ratios = {}, [], {}, {}
    ring_polygons = kdb.Region()
    for r in rings:
        poly = layer_region(
            create_resonator("ring", r.radius, r.width, 0.0, layer=lv["wg"]), lv["wg"]
        )
        ring_polygons += poly.moved(round(r.cx / gf.kcl.dbu), round(r.cy / gf.kcl.dbu))
    reach = max(r.radius + r.width for r in rings)
    for r in on:
        sign = 1 if r.direction == "up" else -1
        out = r.radius + r.width / 2
        beyond = [b for b in r.buses if sign * (b.y - r.cy) > out]
        if len(beyond) > 1:
            raise ValueError(
                f"the {r.tag} heater leads would cross more than one bus: not supported"
            )
        used[r.tag] = offs.get(r.tag, 0.0)
        beyond_bus = beyond[0] if beyond else None

        def attempt(extra: float, r=r, beyond=beyond, beyond_bus=beyond_bus):
            """Heater with the crossing columns `extra` outside the arc ends, with the measured ring separation at every crossing."""
            comp, found = heater_with_leads(
                layers, r.radius, r.width, r.direction, heater, crossing, offset=used[r.tag],
                centre=(r.cx, r.cy), crossing=beyond_bus, fan_out=False, ring=r.tag, column_extra=extra,
            )  # fmt: skip
            for x in found:
                sep = min(
                    ring_separation_at(
                        x["x"], bus.y, bus.width, ring_polygons, x["patch_width"] / 2, reach
                    )
                    for bus in beyond
                )
                x["min_ring_separation"] = (
                    None if math.isinf(sep) else round(sep, DIGITS)
                )  # None: no ring at that x
                x["crossing_clear_of_rings"] = bool(
                    sep >= crossing.bridge_clearance - MEASURE_STEPS * gf.kcl.dbu
                )
            return comp, found

        # Criterion: it is the measured edge-to-edge distance between the crossed bus and every ring at the crossing.
        # The leads leave the arc ends straight; only where that measurement fails are the columns moved outward, by the least distance
        # (doubling search, then bisection), so a lead is never swung out to a ring radius from the coupling point.
        def feasible(extra: float):
            try:
                comp, found = attempt(extra)
            except ValueError:
                return None
            if not all(x["crossing_clear_of_rings"] for x in found):
                return None
            if (
                extra == 0
            ):  # straight leads have no sideways run, so no notch of the kind that needs this check
                return comp, found
            heater_metal = kdb.Region(
                comp.shapes(gf.get_layer(layers["heater"]))
            ).merged()  # merged: touching pieces are one shape, not a notch
            space = round(get_constraints().heater_min_space / gf.kcl.dbu)
            return (
                (comp, found)
                if heater_metal.space_check(
                    space, False, kdb.Region.Euclidian, DECK_ANGLE_LIMIT
                ).is_empty()
                else None
            )  # no notch narrower than the heater-metal space, measured as the official deck does (euclidian, angle limit)

        best = feasible(0.0)
        if best is None and fan_out and beyond_bus is not None:
            lo, hi = 0.0, EXTRA_START
            while (best := feasible(hi)) is None and hi < EXTRA_LIMIT:
                lo, hi = hi, hi * GROWTH
            if best is not None:
                for _ in range(EXTRA_BISECTIONS):
                    mid = (lo + hi) / GROWTH
                    got = feasible(mid)
                    if got is None:
                        lo = mid
                    else:
                        hi, best = mid, got
        comp, found = best if best is not None else attempt(0.0)
        if not all(x["crossing_clear_of_rings"] for x in found):
            raise ValueError(
                f"a {r.tag} heater lead would cross a bus closer to a ring than the crossing keep-out: allow fan_out"
            )
        crossings += found
        ratios[r.tag] = comp.info["lead_to_arc_squares_ratio"]
        ref = c << comp
        ref.dmove((r.cx, r.cy))
        for k in ("1", "2"):
            c.add_port(name=f"e_{r.tag}_{k}", port=ref.ports[f"e{k}"])
        regions[r.tag] = _placed(comp, layers["heater"], r.cx, r.cy)
    return regions, crossings, used, given, ratios


def _placed(comp: gf.Component, layer, cx: float, cy: float) -> kdb.Region:
    return kdb.Region(comp.shapes(gf.get_layer(layer))).moved(
        round(cx / gf.kcl.dbu), round(cy / gf.kcl.dbu)
    )


def check_heaters(
    heaters: dict[str, kdb.Region],
    rings: dict[str, kdb.Region],
    buses: kdb.Region,
    min_space: float,
    given: bool,
) -> float | None:
    """A heater may only lie over its own ring (never over another ring or a bus); returns the heater-to-heater distance.

    The distance is measured on the polygons and must meet `min_space` unless the offsets were given by the caller.
    """
    for tag, hr in heaters.items():
        for what, other in [("a bus", buses)] + [
            (f"the {t} ring", rg) for t, rg in rings.items() if t != tag
        ]:
            if not (hr & other).is_empty():
                raise ValueError(
                    f"the {tag} heater runs over {what} (check lead directions and radii)"
                )
    if len(heaters) != 2:
        return None
    a, b = heaters.values()
    gap = heater_distance(a, b)
    if not given and gap < min_space - SLACK_STEPS * gf.kcl.dbu:
        raise ValueError(
            "heater-to-heater distance on the polygons is below the heater-metal minimum space"
        )
    return gap


# -------------------------------------------------------------------------------------------------------------------- metadata


def write_common_info(
    c: gf.Component,
    rules: Constraints,
    *,
    name: str,
    topology: str,
    gaps: dict[str, float],
    couplers: bool,
    placeholders,
    facet_port_y: dict[str, float],
    crossings: list[dict],
    offsets: dict[str, float],
    heater_gap: float | None,
    port_map: dict[str, list[str]],
    bus_roles: dict[str, str],
    centres: dict[str, list[float]],
    lead_ratios: dict[str, float],
) -> None:
    """Metadata keys both devices carry with the same meaning."""
    info = c.info
    info["name"] = name
    info["topology"] = topology
    info.update(gaps)
    info["below_recommended_space"] = [k for k, v in gaps.items() if v < rules.wg_rec_space]
    info["couplers"] = couplers
    info["placeholders"] = list(placeholders)
    info["port_map"] = port_map
    info["bus_roles"] = bus_roles
    info["facet_port_y"] = facet_port_y
    info["centres"] = centres
    info["lead_crossings"] = len(crossings)
    info["crossings"] = crossings
    info["lead_to_arc_squares_ratio"] = dict(lead_ratios)
    info["lead_to_arc_squares_note"] = "estimate, sheet resistance cancels"
    info["heater_offset_um"] = {t: round(o, DIGITS) for t, o in offsets.items()}
    info["heater_offset_note"] = OFFSET_NOTE if any(offsets.values()) else "no offset"
    if heater_gap is not None:
        info["heater_gap_um"] = round(heater_gap, DIGITS)
