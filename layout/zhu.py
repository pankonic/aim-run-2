"""Zhu device (Z = Zhu et al.): resonantly coupled rings, two buses, four facet couplers.

Orientation of Zhu Fig. 1c (p2) and Fig. 2a (p3): bus i (pump, Through) is the top straight bus, the resonant-coupler ring (RC) sits
upper right under it (point coupler, or a pulley); the nonlinear ring (NR) sits lower left, coupled to the RC at an edge-to-edge gap
and to the bottom bus ii (drop) through a pulley wrapped on the NR's bottom. The pump enters o_L_i; the RC runs clockwise and the
NR counter-clockwise, the drop leaves at o_R_ii. Origin: bus ii centreline is y = 0, the NR centre is at x = 0.
Heater leads leave each ring away from its own bus (RC down across bus ii, NR up across bus i). A thin composer like `layout/victor_torres.py`: rings from `create_resonator`, pulleys from
`pulley_coupler`, heaters and their bridged leads from `layout/assembly.py` and `layout/leads.py`, facet couplers from
`edge_coupler`. Geometry only: no die placement. Constraint values come from `layout/constraints.py`; nothing here is a technology
number.
"""

import math

import gdsfactory as gf
import klayout.db as kdb

from layout import defaults
from layout.assembly import (
    RingHeater,
    attach_facets,
    check_heaters,
    contact_offset,
    place_heaters,
    straight_bus,
    validate_inputs,
    waveguide_parts,
    write_common_info,
)
from layout.constraints import get_constraints
from layout.couplers import pulley_coupler
from layout.layers import levels
from layout.leads import BusCrossing
from layout.measure import MEASURE_STEPS, check_clear, check_gap, snap
from layout.resonator import create_resonator
from layout.settings import (
    DEFAULT_BUS,
    DEFAULT_COUPLER,
    DEFAULT_CROSSING,
    DEFAULT_HEATER,
    BusSettings,
    CouplerSettings,
    CrossingSettings,
    HeaterSettings,
    resolve_coupler,
    resolve_heater,
)

DIGITS = 4  # metadata rounding
RC_COUPLINGS = ("point", "pulley")
PLACED_STEPS = 3  # grid steps a gap may differ from the request when the centres are computed and snapped (as the tolerance of pulley_coupler)


def _check_zhu_arguments(
    rules, coupling, radii, widths, gaps, wraps, positive, bus, directions, offsets
):
    validate_inputs(
        rules,
        radii=radii,
        widths=widths,
        gaps=gaps,
        bus=bus,
        directions=directions,
        offsets=offsets,
    )
    if coupling not in RC_COUPLINGS:
        raise ValueError(f"rc_bus_coupling must be one of {RC_COUPLINGS}")
    if any(not (math.isfinite(v) and v > 0) for v in positive.values()):
        raise ValueError(f"{', '.join(positive)} must be positive finite numbers")
    for name, wrap in wraps.items():
        if not 0 < wrap < 180:
            raise ValueError(f"{name} must be between 0 and 180 degrees")
    if coupling == "pulley" and "rc_wrap_angle" not in wraps:
        raise ValueError("rc_wrap_angle is required for the pulley RC coupler")
    if coupling == "point" and "rc_wrap_angle" in wraps:
        raise ValueError("rc_wrap_angle only applies to rc_bus_coupling='pulley'")


def _zhu_draw(
    c: gf.Component,
    name: str,
    nr_radius: float,
    rc_radius: float,
    nr_width: float,
    rc_width: float,
    gap_rc_nr: float,
    rc_bus_gap: float,
    rc_bus_width: float,
    nr_bus_gap: float,
    nr_bus_width: float,
    nr_wrap_angle: float,
    rc_wrap_angle: float,
    rc_bus_coupling: str,
    rc_bus_ii_clearance: float,
    bend_radius: float,
    nr_pulley_width: float | None,
    rc_pulley_width: float | None,
    taper_length: float,
    heater_rc: bool,
    heater_nr: bool,
    bus: BusSettings,
    heater: HeaterSettings,
    coupler: CouplerSettings,
    crossing: CrossingSettings,
    heater_offsets: tuple | None,
    fan_out: bool,
    lead_rc: str,
    lead_nr: str,
    couplers: bool,
    label_prefix: str,
    placeholders: tuple,
) -> gf.Component:
    """Draw the device into `c` (a plain function: the public factory is the cell)."""
    rules = get_constraints()
    wg = levels()["wg"]
    rc_outer, nr_outer = rc_radius + rc_width / 2, nr_radius + nr_width / 2

    # place the rings (Zhu Fig. 1c, 2a): the NR sits lower left on the bottom bus ii (pulley wrapped on its bottom, tails on y = 0),
    # the RC upper right under the top bus i
    rc = create_resonator(
        kind="ring", radius=rc_radius, width=rc_width, straight_length=0.0, layer=wg
    )
    nr = create_resonator(
        kind="ring", radius=nr_radius, width=nr_width, straight_length=0.0, layer=wg
    )
    nr_pulley = nr_bus_width if nr_pulley_width is None else nr_pulley_width
    rc_pulley = rc_bus_width if rc_pulley_width is None else rc_pulley_width
    pulley_nr = pulley_coupler(
        nr_radius, nr_width, nr_pulley, nr_bus_gap, nr_wrap_angle, nr_outer, bend_radius, wg,
        access_width=nr_bus_width if nr_pulley != nr_bus_width else None, taper_length=taper_length,
    )  # fmt: skip
    pulley_rc = None
    if rc_bus_coupling == "pulley":
        pulley_rc = pulley_coupler(
            rc_radius, rc_width, rc_pulley, rc_bus_gap, rc_wrap_angle, rc_outer, bend_radius, wg,
            access_width=rc_bus_width if rc_pulley != rc_bus_width else None, taper_length=taper_length,
        )  # fmt: skip
        rc_reach = float(pulley_rc.ports["o1"].dcenter[1])  # bus i above the RC centre
    else:
        rc_reach = rc_outer + rc_bus_gap + rc_bus_width / 2
    nr_cy = snap(float(pulley_nr.ports["o1"].dcenter[1]))
    # the RC height follows from its clearance to bus ii, its distance to the NR from the gap: dx = +sqrt(d^2 - dy^2)
    rc_cy = snap(nr_bus_width / 2 + rc_bus_ii_clearance + rc_outer)
    y_i = snap(rc_cy + rc_reach)
    rc_cx = snap(
        contact_offset(
            rc_outer,
            nr_outer,
            gap_rc_nr,
            rc_cy - nr_cy,
            "the RC height above the NR (clearance to bus ii too large for the gap)",
        )
    )
    (c << nr).dmove((0, nr_cy))
    (c << rc).dmove((rc_cx, rc_cy))

    # place the buses: bus ii (bottom, drop) is straight, its tails meet the NR pulley; bus i (top, pump) is straight or meets the RC pulley
    pn = c << pulley_nr
    pn.dmirror_y()
    pn.dmove((0, nr_cy))
    x_start = -nr_outer - bus.overhang
    x_end = rc_cx + rc_outer + bus.overhang
    taper = bus.end_taper or 0.0
    end_i, end_ii = (
        bus.end_width or rc_bus_width,
        bus.end_width or nr_bus_width,
    )  # width at the facet ends
    ends_i = {"end_left": end_i, "end_right": end_i, "taper": taper}
    straight_bus(
        c,
        x_start,
        float(pn.ports["o1"].dcenter[0]),
        0.0,
        nr_bus_width,
        wg,
        end_left=end_ii,
        taper=taper,
    )
    straight_bus(
        c,
        float(pn.ports["o2"].dcenter[0]),
        x_end,
        0.0,
        nr_bus_width,
        wg,
        end_right=end_ii,
        taper=taper,
    )
    if pulley_rc is None:
        straight_bus(c, x_start, x_end, y_i, rc_bus_width, wg, **ends_i)
    else:
        pr = c << pulley_rc
        pr.dmove((rc_cx, rc_cy))
        straight_bus(
            c,
            x_start,
            float(pr.ports["o1"].dcenter[0]),
            y_i,
            rc_bus_width,
            wg,
            end_left=end_i,
            taper=taper,
        )
        straight_bus(
            c,
            float(pr.ports["o2"].dcenter[0]),
            x_end,
            y_i,
            rc_bus_width,
            wg,
            end_right=end_i,
            taper=taper,
        )
    ends = []
    for bname, y, bw in (("i", y_i, end_i), ("ii", 0.0, end_ii)):
        ends += [(bname, "left", x_start, y, bw), (bname, "right", x_end, y, bw)]

    # place the heaters and their leads: bus i couples the RC, bus ii the NR; leads leave each ring away from its own bus
    nr_point, rc_point = (0.0, nr_radius), (rc_cx, rc_radius)
    cross = (
        BusCrossing("i", y_i, rc_bus_width, rc_point[0], rc_point[1], ()),
        BusCrossing("ii", 0.0, nr_bus_width, nr_point[0], nr_point[1], ()),
    )
    rings = [
        RingHeater("rc", heater_rc, rc_radius, rc_width, rc_cx, rc_cy, lead_rc, cross),
        RingHeater("nr", heater_nr, nr_radius, nr_width, 0.0, nr_cy, lead_nr, cross),
    ]
    h_regions, crossings, offsets, given, ratios = place_heaters(
        c, rings, heater, crossing, ring_gap=gap_rc_nr, offsets=heater_offsets, fan_out=fan_out
    )

    # attach the facet couplers and labels
    facet_port_y = attach_facets(c, ends, coupler, label_prefix, couplers)

    # post-build checks: gaps measured on the polygons, clearances, heaters, crossings
    poly_rings, poly_buses = waveguide_parts(c)
    if len(poly_rings) != 2 or len(poly_buses) != 2:
        raise ValueError("the waveguides merge or overlap: expected two rings and two buses")
    reg_nr, reg_rc = (kdb.Region(p) for p in sorted(poly_rings, key=lambda p: p.bbox().center().x))
    reg_ii, reg_i = (kdb.Region(p) for p in poly_buses)
    check_gap("gap_rc_nr", reg_rc, reg_nr, gap_rc_nr, PLACED_STEPS)
    check_gap(
        "rc_bus_gap",
        reg_rc,
        reg_i,
        rc_bus_gap,
        PLACED_STEPS if rc_bus_coupling == "pulley" else MEASURE_STEPS,
    )
    check_gap("nr_bus_gap", reg_nr, reg_ii, nr_bus_gap, PLACED_STEPS)
    check_clear("bus i and the NR", reg_i, reg_nr, max(rules.wg_min_space, bus.headroom))
    check_clear("bus ii and the RC", reg_ii, reg_rc, max(rules.wg_min_space, bus.headroom))
    if "rc" in h_regions:
        check_clear("the RC heater and bus ii", h_regions["rc"], reg_ii, crossing.bridge_clearance)
    heater_gap = check_heaters(
        h_regions, {"rc": reg_rc, "nr": reg_nr}, reg_i + reg_ii, rules.heater_min_space, given
    )

    # metadata
    write_common_info(
        c, rules, name=name,
        topology="resonantly coupled rings (Z Fig. 1c, 2a): RC upper right pumped on the top bus i, NR lower left drops on the bottom bus ii",
        gaps={"gap_rc_nr": gap_rc_nr, "rc_bus_gap": rc_bus_gap, "nr_bus_gap": nr_bus_gap},
        couplers=couplers, placeholders=placeholders, facet_port_y=facet_port_y,
        crossings=crossings, offsets=offsets, heater_gap=heater_gap,
        port_map={"i": ["o_L_i", "o_R_i"], "ii": ["o_L_ii", "o_R_ii"]},
        bus_roles={"i": "top bus: pump, Through, couples the RC", "ii": "bottom bus: drop, couples the NR"},
        lead_ratios=ratios,
        centres={"rc": [round(rc_cx, DIGITS), round(rc_cy, DIGITS)], "nr": [0.0, round(nr_cy, DIGITS)]},
    )  # fmt: skip
    info = c.info
    info["nr_radius"], info["rc_radius"] = nr_radius, rc_radius
    info["nr_width"], info["rc_width"] = nr_width, rc_width
    info["rc_bus_width"], info["nr_bus_width"] = rc_bus_width, nr_bus_width
    info["rc_bus_coupling"] = rc_bus_coupling
    info["nr_wrap_angle"] = nr_wrap_angle
    info["nr_pulley_width"], info["rc_pulley_width"] = nr_pulley, rc_pulley
    if rc_bus_coupling == "pulley":
        info["rc_wrap_angle"] = rc_wrap_angle
    info["nr_centreline_length"] = nr.info["centreline_length"]
    info["rc_centreline_length"] = rc.info["centreline_length"]
    info["rc_bus_ii_clearance"] = rc_bus_ii_clearance
    info["rc_nr_theta_deg"] = round(math.degrees(math.atan2(rc_cy - nr_cy, rc_cx)), DIGITS)
    info["bus_i_y"] = round(y_i, DIGITS)
    info["bus_ii_y"] = 0.0
    info["port_roles"] = {
        "o_L_i": "pump in",
        "o_R_i": "through",
        "o_R_ii": "drop",
        "o_L_ii": "unused (reverse)",
    }
    info["fan_out"] = fan_out
    return c


@gf.cell
def create_zhu_device(
    nr_radius: float = defaults.ZHU_DEV2["nr_radius"],
    rc_radius: float = defaults.ZHU_DEV2["rc_radius"],
    nr_width: float = defaults.ZHU_DEV2["nr_width"],
    rc_width: float = defaults.ZHU_DEV2["rc_width"],
    *,
    gap_rc_nr: float | None = defaults.ZHU_DEV2["gap_rc_nr"],
    rc_bus_gap: float = defaults.ZHU_DEV2["rc_bus_gap"],
    rc_bus_width: float = defaults.ZHU_DEV2["rc_bus_width"],
    nr_bus_gap: float = defaults.ZHU_DEV2["nr_bus_gap"],
    nr_bus_width: float = defaults.ZHU_DEV2["nr_bus_width"],
    nr_wrap_angle: float = defaults.ZHU_DEV2["nr_wrap_angle"],
    rc_bus_ii_clearance: float = defaults.ZHU_DEV2["rc_bus_ii_clearance"],
    bend_radius: float = defaults.ZHU_DEV2["bend_radius"],
    bus: BusSettings = DEFAULT_BUS,
    heater: HeaterSettings = DEFAULT_HEATER,
    coupler: CouplerSettings = DEFAULT_COUPLER,
    crossing: CrossingSettings = DEFAULT_CROSSING,
    rc_wrap_angle: float | None = defaults.ZHU_DEV2["rc_wrap_angle"],
    nr_pulley_width: float | None = None,
    rc_pulley_width: float | None = None,
    pulley_taper_length: float = defaults.PULLEY_COUPLER["taper_length"],
    name: str = "",
    rc_bus_coupling: str = defaults.ZHU_DEV2["rc_bus_coupling"],
    heater_rc: bool = True,
    heater_nr: bool = True,
    heater_offsets: tuple[float, float] | None = None,
    fan_out: bool = True,
    heater_lead_direction_rc: str = "down",
    heater_lead_direction_nr: str = "up",
    couplers: bool = True,
    label_prefix: str = "",
    placeholders: tuple = (),
) -> gf.Component:
    """Zhu device from centreline radii and widths (um, all required; no table lookup). `name` is free text kept in the metadata.

    Every gap is edge to edge and has no default; `bus`, `heater`, `coupler` and `crossing` group the settings. The RC-bus coupler
    is a pulley (default, `rc_wrap_angle`) or a point coupler; the NR-bus coupler is always a pulley with Euler transitions of
    `bend_radius`. A pulley bus keeps `nr_bus_width` / `rc_bus_width` outside its wrap and takes `nr_pulley_width` / `rc_pulley_width`
    (None: the same) inside it, with a linear taper of `pulley_taper_length` at each end. Bus i (top, pump, Through) is `i`, bus ii (bottom, drop) is `ii`; both buses are straight away from the pulleys, so
    bus i follows the RC at `rc_bus_gap`; the RC height follows from `rc_bus_ii_clearance` (edge to edge, RC to bus ii), its distance to the NR from
    `gap_rc_nr` (None: the smallest allowed gap of the active PDK; dx = +sqrt(d^2 - dy^2); `rc_nr_theta_deg` in the metadata). Facet ports are not on a slot grid. Optical ports: o_L_i, o_R_i,
    o_L_ii, o_R_ii (facet tips with `couplers=True`, bus ends otherwise); heater pads e_rc_1, e_rc_2, e_nr_1, e_nr_2.
    `label_prefix` + "i"/"ii" is written beside each facet coupler. Heater leads cross the opposite bus on the pad-metal level;
    with `fan_out` a lead that would cross closer to the bus coupling point than max(ring radius, keep-out) is moved away from it,
    without it that is an error. `heater_offsets` = (rc, nr) inward arc offsets; None computes them from the heater-metal minimum
    space. `placeholders` names the arguments that are test values. Not done: racetracks.
    """
    rules = get_constraints()
    heater, coupler = resolve_heater(heater), resolve_coupler(coupler)
    if gap_rc_nr is None:  # the smallest allowed gap of the active PDK
        gap_rc_nr = rules.wg_rec_space
    wraps = {"nr_wrap_angle": nr_wrap_angle} | (
        {} if rc_wrap_angle is None else {"rc_wrap_angle": rc_wrap_angle}
    )
    _check_zhu_arguments(
        rules, rc_bus_coupling, (nr_radius, rc_radius), (nr_width, rc_width, rc_bus_width, nr_bus_width, *(w for w in (nr_pulley_width, rc_pulley_width) if w is not None)),
        (gap_rc_nr, rc_bus_gap, nr_bus_gap), wraps, {"rc_bus_ii_clearance": rc_bus_ii_clearance, "bend_radius": bend_radius}, bus,
        (heater_lead_direction_rc, heater_lead_direction_nr), heater_offsets,
    )  # fmt: skip
    return _zhu_draw(
        gf.Component(),
        name, nr_radius, rc_radius, nr_width, rc_width, gap_rc_nr, rc_bus_gap, rc_bus_width, nr_bus_gap, nr_bus_width,
        nr_wrap_angle, 0.0 if rc_wrap_angle is None else rc_wrap_angle, rc_bus_coupling, rc_bus_ii_clearance, bend_radius,
        nr_pulley_width, rc_pulley_width, pulley_taper_length,
        heater_rc, heater_nr, bus, heater, coupler, crossing,
        None if heater_offsets is None else tuple(heater_offsets), fan_out,
        heater_lead_direction_rc, heater_lead_direction_nr, couplers, label_prefix, tuple(placeholders),
    )  # fmt: skip
