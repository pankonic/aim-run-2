"""Heater whose leads cross a bus on the pad-metal level: one implementation for every device.

The two leads leave the heater arc ends, run sideways to a crossing column, go up to the pad side, and return to the pad column.
Heater metal is cut at the bus; a pad-metal bridge joins the two ends through via stacks, so heater metal never lies over a bus and
each lead crosses perpendicular, once. With `fan_out` a column that would be closer than max(ring radius, keep-out) to the bus's
coupling point is moved away from it. Rule values come from the active PDK through `layout/constraints.py`.
"""

import math
from dataclasses import dataclass
from itertools import pairwise

import gdsfactory as gf
import klayout.db as kdb

from layout.constraints import effective_curve_edge, get_assumptions, get_constraints
from layout.heaters import SLACK_STEPS, array_offset, array_span, ring_heater
from layout.measure import MEASURE_STEPS, box, rect
from layout.settings import CrossingSettings, HeaterSettings

DIGITS = 4  # metadata rounding
NO_SHIFT = 0.0  # assumed value: no outward move of the lead columns (straight leads)


@dataclass(frozen=True)
class BusCrossing:
    """A straight horizontal bus a lead crosses, in the device frame (um).

    `coupling_x`, `coupling_radius`: where the bus couples the ring the lead rule is measured from, and that ring's centreline radius.
    `others`: further coupling points of the same bus, each (x, ring radius); recorded per crossing, not enforced.
    """

    name: str
    y: float
    width: float
    coupling_x: float
    coupling_radius: float
    others: tuple[tuple[float, float], ...]


def _columns(s, cx, crossing, cs, fan_out, extra):
    """Signed crossing columns (relative to the ring centre) of the left and right lead."""
    need = max(crossing.coupling_radius, cs.bridge_clearance)
    cols = []
    for side in (-1, 1):
        base = side * (s / 2 + extra)
        off = cx + base - crossing.coupling_x
        if abs(off) >= need or not fan_out:
            cols.append(base)
        else:
            away = 1 if off > 0 else -1 if off < 0 else side
            cols.append(crossing.coupling_x + away * (need + cs.coupling_margin) - cx)
    return cols


def _wedge_fill(side, s, y0, rh, w, col, sign, rules) -> kdb.Region:
    """Heater metal that fills the narrow notch between the sideways run and the arc (the notch would break the heater-metal space).

    It reaches from the arc end to where the arc has fallen the minimum space below the run, and is bounded below by the arc.
    """
    dbu = gf.kcl.dbu
    outer = rh + w / 2
    y_floor = (
        y0 - w - rules.heater_min_space - SLACK_STEPS * dbu
    )  # level of the run's lower edge minus the space
    reach = min(abs(col), math.sqrt(max(outer**2 - y_floor**2, 0.0)))
    if reach <= s / 2:
        return kdb.Region()
    y_lo = math.sqrt(outer**2 - reach**2) - w
    ya, yb = sorted((sign * y_lo, sign * y0))
    x0, x1 = sorted((side * (s / 2 - w / 2), side * reach))
    inner = rh  # the disk reaches the arc centreline, so the fill overlaps the arc band and no sliver is left
    n = math.ceil(2 * math.pi * inner / effective_curve_edge()) + 1
    disk = kdb.Region(
        kdb.DPolygon(
            [
                kdb.DPoint(
                    inner * math.cos(2 * math.pi * k / n), inner * math.sin(2 * math.pi * k / n)
                )
                for k in range(n)
            ]
        ).to_itype(dbu)
    )
    return kdb.Region(box(x0, ya, x1, yb)) - disk


def heater_with_leads(
    layers: dict,
    radius: float,
    ring_width: float,
    direction: str,
    hs: HeaterSettings,
    cs: CrossingSettings,
    *,
    offset: float,
    centre: tuple[float, float],
    crossing: BusCrossing | None,
    fan_out: bool,
    ring: str,
    column_extra: float | None = None,
) -> tuple[gf.Component, list[dict]]:
    """Heater over a ring (centre at the origin of the result) and the list of its lead crossings (empty without `crossing`).

    `layers` maps heater, via, line, opening; `centre` is where the result will be placed (the crossing is given in the device
    frame). `column_extra` moves both crossing columns outward from the arc ends by that distance (a short sideways run). Raises ValueError when the bridge does not fit between the arc and the bus.
    """
    rules, assumed = get_constraints(), get_assumptions()
    dbu = gf.kcl.dbu
    sign = 1 if direction == "up" else -1
    w, ps, pp, n = hs.heater_width, hs.pad_size, hs.pad_pitch, hs.via_array

    def build(clearance: float) -> gf.Component:
        return ring_heater(
            layers=layers, radius=radius, ring_width=ring_width, lead_direction=direction,
            via_array=n, pad_clearance=clearance, lead_margin=hs.lead_margin,
            pad_standoff=hs.pad_standoff, max_opening_deg=hs.max_opening_deg, heater_width=w,
            pad_size=ps, pad_pitch=pp, heater_offset=offset,
        )  # fmt: skip

    base = build(hs.pad_clearance)
    arc_len = (radius - offset) * math.radians(360 - base.info["arc_opening_deg"])
    if crossing is None:
        base.info["lead_to_arc_squares_ratio"] = round(
            (base.info["heater_squares"] * w - arc_len) / arc_len, DIGITS
        )
        return base, []
    vp = assumed.via_pitch
    enc = rules.via_in_metal + assumed.patch_margin
    px, py = array_span(n[0], vp, rules.via_size, enc), array_span(n[1], vp, rules.via_size, enc)
    vy = array_span(n[1], vp, rules.via_size, 0.0)
    line_w = max(array_span(n[0], vp, rules.via_size, rules.via_in_line), rules.line_min_width)
    rh = radius - offset
    half = math.radians(base.info["arc_opening_deg"] / 2)
    s, y0 = 2 * rh * math.sin(half), rh * math.cos(half)
    cx, cy = centre
    ahead = sign * (
        crossing.y - cy
    )  # distance of the bus centre beyond the ring centre, along the leads
    u_n, u_f = ahead - crossing.width / 2, ahead + crossing.width / 2
    u_a = u_n - cs.bridge_clearance - py / 2
    if u_a - py / 2 - y0 < rules.heater_min_space + SLACK_STEPS * gf.kcl.dbu:
        u_a = (
            y0 + py / 2
        )  # patch A sits on top of the sideways run (no notch narrower than the heater-metal space)
    clear_a = u_n - (u_a + py / 2)
    u_b = u_f + cs.bridge_clearance + py / 2
    # the return run keeps the heater-metal space to patch B, else the slot between them breaks the rule
    u_t = max(u_b + py / 2, u_f + w / 2 + cs.bridge_clearance) + max(
        cs.straight_extra, rules.heater_min_space + w / 2
    )
    if clear_a < rules.wg_min_space:
        raise ValueError("no room for a bridge patch between the heater arc end and the bus")
    if (u_b - py / 2) - (u_a + py / 2) < rules.heater_min_space:
        raise ValueError(
            "the cut in the heater lead would be narrower than the heater-metal minimum spacing"
        )
    bridge_top = u_b + vy / 2 + rules.via_in_line  # far end of the pad-metal bridge
    y_need = max(
        u_t + py / 2, bridge_top + rules.line_min_space + ps / 2
    )  # the pads keep their line-level space to the bridge
    y_pad = sign * base.ports["e1"].dcenter[1] - ps / 2
    if (
        y_pad < y_need
    ):  # pads farther out: clearance from the absolute target, as ring_heater takes the larger of two terms
        base = build(y_need - (radius + ring_width / 2) - ps / 2)
        y_pad = sign * base.ports["e1"].dcenter[1] - ps / 2
        if y_pad < y_need - MEASURE_STEPS * dbu:
            raise ValueError("the pad is too close to the bus for a crossing lead")
    cols = _columns(s, cx, crossing, cs, fan_out, NO_SHIFT if column_extra is None else column_extra)
    if cols[1] - cols[0] < px + rules.heater_min_space:
        raise ValueError(
            f"the {ring} heater leads would collide at the crossing: widen the ring or the pad pitch"
        )

    c = gf.Component()
    ref = c << base
    c.add_ports(ref.ports)
    c.flatten()
    idx = gf.get_layer(layers["heater"])
    reach = max(max(abs(x) for x in cols), pp / 2 + px / 2) + w
    ylo, yhi = sorted((sign * y0, sign * (y_pad + ps)))
    old = kdb.Region(box(-reach, ylo, reach, yhi))  # original leads, fan-outs and pad patches
    new, cut = kdb.Region(), kdb.Region()
    crossings = []
    lead_len = 0.0
    for lead, (side, col) in enumerate(zip((-1, 1), cols, strict=True)):
        pts = [(side * s / 2, y0 - w / 2)]
        if abs(col - side * s / 2) > dbu:
            pts.append((col, y0 - w / 2))
        pts.append((col, u_t))
        if abs(col - side * pp / 2) > dbu:
            pts.append((side * pp / 2, u_t))
        pts.append((side * pp / 2, y_pad))
        path = kdb.DPath([kdb.DPoint(x, sign * u) for x, u in pts], w, w / 2, 0.0)
        lead_len += sum(math.dist(a, b) for a, b in pairwise(pts)) - (
            (u_b - py / 2) - (u_a + py / 2)
        )  # heater metal only: the cut is bridged
        new.insert(path.polygon().to_itype(dbu))
        if abs(col - side * s / 2) > dbu:
            new += _wedge_fill(side, s, y0, rh, w, col, sign, rules)
        new.insert(
            box(
                side * pp / 2 - px / 2,
                sign * y_pad - py / 2,
                side * pp / 2 + px / 2,
                sign * y_pad + py / 2,
            )
        )
        ya, yb = sorted((sign * (u_a + py / 2), sign * (u_b - py / 2)))
        cut.insert(box(col - w, ya, col + w, yb))
        for u in (u_a, u_b):
            new.insert(box(col - px / 2, sign * u - py / 2, col + px / 2, sign * u + py / 2))
            for ix in range(n[0]):
                for iy in range(n[1]):
                    rect(c, layers["via"], col + array_offset(ix, n[0], vp), sign * u + array_offset(iy, n[1], vp), rules.via_size, rules.via_size)  # fmt: skip
        lo, hi = u_a - vy / 2 - rules.via_in_line, u_b + vy / 2 + rules.via_in_line
        rect(c, layers["line"], col, sign * (lo + hi) / 2, line_w, hi - lo)
        xa = cx + col
        crossings.append(
            {
                "ring": ring,
                "bus": crossing.name,
                "lead": lead,
                "x": round(xa, DIGITS),
                "distance_to_coupling": round(abs(xa - crossing.coupling_x), DIGITS),
                "patch_width": round(px, DIGITS),
                "bridge_length": round(hi - lo, DIGITS),
                "patch_to_bus_before": round(clear_a, DIGITS),
            }
        )
    merged = ((kdb.Region(c.shapes(idx)) - old) + (new - cut)).merged()
    c.shapes(idx).clear()
    c.shapes(idx).insert(merged)
    c.info["lead_to_arc_squares_ratio"] = round(lead_len / arc_len, DIGITS)
    return c, crossings
