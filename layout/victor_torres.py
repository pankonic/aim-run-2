"""Pumped main ring plus a small auxiliary ring on one common bus (reference topology), optional second bus (option A).

`create_victor_torres_device` builds one common bus, a main ring and an auxiliary ring between ring and bus (ring-ring, main-bus and
aux-bus gaps) and, with `second_bus=True`, the owner-approved option A: a second bus on the far side of the main ring, coupled to the
main ring only. It is a thin composer: rings from `create_resonator`, heaters and their bridged
leads from `layout/assembly.py` and `layout/leads.py`, facet couplers from `edge_coupler`, measurements from `layout/measure.py`.
All gaps are edge-to-edge and every geometric value is an explicit argument: no device table lives here (published values and
device names belong in `dies/`).

Geometry: both buses are straight and horizontal. The auxiliary ring sits between the main ring and bus i on the +x
side: the aux-bus gap sets its height dy, the ring-ring gap the centre distance d, and dx = sqrt(d^2 - dy^2).
"""

import math

import gdsfactory as gf
import klayout.db as kdb

from layout import defaults
from layout.assembly import (
    RingHeater,
    attach_facets,
    check_heaters,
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
from layout.measure import check_clear, check_gap, snap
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
SOURCE_REFERENCE = "published topology"
SOURCE_OPTION_A = "modified (external loading added, not published)"
NOT_DONE = "NOT DONE: S-bends to the facet slot grid (facet ports sit at the bus heights, see facet_port_y)"


def _aux_position(rm_out, ra_out, gap_rr, gap_ab, bus_y, bus_w, reach=None):
    """Aux ring centre on the +x side: the aux-bus gap sets its height (`reach` above the bus when a pulley wraps it), the ring-ring gap
    the centre distance d, dx = sqrt(d^2 - dy^2)."""
    y = bus_y + (bus_w / 2 + gap_ab + ra_out if reach is None else reach)
    d = rm_out + ra_out + gap_rr
    if d < abs(y):
        raise ValueError(
            "no placement: the centre distance is shorter than the aux ring height (ring-ring gap too small for the aux-bus gap)"
        )
    return math.sqrt(d * d - y * y), y


def _check_arguments(
    rules,
    radii,
    widths,
    gaps,
    bus,
    directions,
    offsets,
    second_bus,
    gap_second_bus,
    second_bus_width,
    aux_wrap_angle=None,
    aux_bend_radius=None,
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
    if radii[0] <= radii[1]:
        raise ValueError("main_radius must be larger than aux_radius")
    if second_bus:
        if gap_second_bus is None:
            raise ValueError("second_bus=True requires gap_second_bus")
        if not (math.isfinite(gap_second_bus) and gap_second_bus >= rules.wg_min_space):
            raise ValueError(
                "gap_second_bus must be finite and at least the waveguide minimum space"
            )
        if second_bus_width is not None and not (
            math.isfinite(second_bus_width) and second_bus_width >= rules.wg_min_width
        ):
            raise ValueError(
                "second_bus_width must be finite and at least the waveguide minimum width"
            )
    elif gap_second_bus is not None or second_bus_width is not None:
        raise ValueError("gap_second_bus and second_bus_width are only valid with second_bus=True")
    if (aux_wrap_angle is None) != (aux_bend_radius is None):
        raise ValueError("aux_wrap_angle and aux_bend_radius go together")
    if aux_wrap_angle is not None and not (
        0 < aux_wrap_angle < 180 and math.isfinite(aux_bend_radius) and aux_bend_radius > 0
    ):
        raise ValueError(
            "aux_wrap_angle must be between 0 and 180 degrees and aux_bend_radius positive"
        )


def _torres_draw(
    c: gf.Component,
    name: str,
    main_radius: float,
    aux_radius: float,
    main_width: float,
    aux_width: float,
    gap_ring_ring: float,
    gap_main_bus: float,
    gap_aux_bus: float,
    bus_width: float,
    second_bus: bool,
    gap_second_bus: float,
    second_bus_width: float,
    heater_main: bool,
    heater_aux: bool,
    bus: BusSettings,
    heater: HeaterSettings,
    coupler: CouplerSettings,
    crossing: CrossingSettings,
    heater_offsets: tuple | None,
    fan_out: bool,
    lead_main: str,
    lead_aux: str,
    couplers: bool,
    label_prefix: str,
    placeholders: tuple,
    aux_wrap_angle: float | None,
    aux_bend_radius: float | None,
) -> gf.Component:
    """Draw the device into `c` (a plain function: the public factory is the cell)."""
    rules = get_constraints()
    wg = levels()["wg"]
    rm_out, ra_out = main_radius + main_width / 2, aux_radius + aux_width / 2
    y_bi = -(rm_out + gap_main_bus + bus_width / 2)
    pulley = None
    if aux_wrap_angle is not None:  # bus i wraps the aux ring (pulley); its tails stay on y_bi
        pulley = pulley_coupler(
            aux_radius,
            aux_width,
            bus_width,
            gap_aux_bus,
            aux_wrap_angle,
            ra_out,
            aux_bend_radius,
            wg,
        )
    reach = None if pulley is None else float(pulley.ports["o1"].dcenter[1])
    x_a, y_a = _aux_position(rm_out, ra_out, gap_ring_ring, gap_aux_bus, y_bi, bus_width, reach)
    if pulley is not None:
        y_a = snap(y_a)

    # place the rings
    c << create_resonator(
        kind="ring", radius=main_radius, width=main_width, straight_length=0, layer=wg
    )
    (
        c
        << create_resonator(
            kind="ring", radius=aux_radius, width=aux_width, straight_length=0, layer=wg
        )
    ).dmove((x_a, y_a))

    # place the buses: both straight and horizontal, the facet couplers follow after the heaters
    x_lo = min(-rm_out, x_a - ra_out) - bus.overhang
    x_hi = max(rm_out, x_a + ra_out) + bus.overhang
    bus_rows = [("i", y_bi, bus_width)]
    if second_bus:
        y_ii = rm_out + gap_second_bus + second_bus_width / 2
        bus_rows.append(("ii", y_ii, second_bus_width))
    ends = []
    taper = bus.end_taper or 0.0
    for bname, y, bw in bus_rows:
        ew = bus.end_width or bw  # width at the facet ends
        if pulley is not None and bname == "i":
            pn = c << pulley
            pn.dmirror_y()
            pn.dmove((x_a, y_a))
            x0 = straight_bus(
                c, x_lo, float(pn.ports["o1"].dcenter[0]), y, bw, wg, end_left=ew, taper=taper
            )[0]
            x1 = straight_bus(
                c, float(pn.ports["o2"].dcenter[0]), x_hi, y, bw, wg, end_right=ew, taper=taper
            )[1]
        else:
            x0, x1 = straight_bus(c, x_lo, x_hi, y, bw, wg, end_left=ew, end_right=ew, taper=taper)
        ends += [(bname, "left", x0, y, ew), (bname, "right", x1, y, ew)]

    # place the heaters and their leads: each ring couples bus i; the main ring also couples bus ii
    main_point, aux_point = (0.0, main_radius), (x_a, aux_radius)
    on_i = {"main": (main_point, (aux_point,)), "aux": (aux_point, (main_point,))}
    rings = []
    for tag, enabled, radius, width, cx, cy, direction in (
        ("main", heater_main, main_radius, main_width, 0.0, 0.0, lead_main),
        ("aux", heater_aux, aux_radius, aux_width, x_a, y_a, lead_aux),
    ):
        own, others = on_i[tag]
        crossings_of = [
            BusCrossing("i", y_bi, bus_width, own[0], own[1], tuple((x, r) for x, r in others))
        ]
        if second_bus:
            crossings_of.append(
                BusCrossing("ii", y_ii, second_bus_width, main_point[0], main_point[1], ())
            )
        rings.append(
            RingHeater(tag, enabled, radius, width, cx, cy, direction, tuple(crossings_of))
        )
    h_regions, crossings, offsets, given, ratios = place_heaters(
        c, rings, heater, crossing, ring_gap=gap_ring_ring, offsets=heater_offsets, fan_out=fan_out
    )

    # attach the facet couplers and labels
    facet_port_y = attach_facets(c, ends, coupler, label_prefix, couplers)

    # post-build checks: gaps measured on the polygons, clearances, heaters, crossings
    poly_rings, poly_buses = waveguide_parts(c)
    if len(poly_rings) != 2 or len(poly_buses) != len(bus_rows):
        raise ValueError("the waveguides merge or overlap: expected two rings and one bus per row")
    reg_main, reg_aux = (kdb.Region(p) for p in sorted(poly_rings, key=lambda p: -p.bbox().width()))
    reg_i = kdb.Region(poly_buses[0])
    reg_ii = kdb.Region(poly_buses[1]) if second_bus else kdb.Region()
    check_gap("gap_ring_ring", reg_main, reg_aux, gap_ring_ring)
    check_gap("gap_main_bus", reg_main, reg_i, gap_main_bus)
    check_gap("gap_aux_bus", reg_aux, reg_i, gap_aux_bus)
    if second_bus:
        check_gap("gap_second_bus", reg_main, reg_ii, gap_second_bus)
        check_clear(
            "the auxiliary ring and the second bus",
            reg_aux,
            reg_ii,
            max(rules.wg_min_space, bus.headroom),
        )
    heater_gap = check_heaters(
        h_regions, {"main": reg_main, "aux": reg_aux}, reg_i + reg_ii, rules.heater_min_space, given
    )

    # metadata
    gaps = {
        "gap_ring_ring": gap_ring_ring,
        "gap_main_bus": gap_main_bus,
        "gap_aux_bus": gap_aux_bus,
    }
    if second_bus:
        gaps["gap_second_bus"] = gap_second_bus
    write_common_info(
        c, rules, name=name,
        topology="main ring and a smaller auxiliary ring on a common bus" + ("; second bus on the main ring (option A)" if second_bus else ""),
        gaps=gaps, couplers=couplers, placeholders=placeholders, facet_port_y=facet_port_y,
        crossings=crossings, offsets=offsets, heater_gap=heater_gap,
        port_map={b: [f"o_L_{b}", f"o_R_{b}"] for b, _, _ in bus_rows},
        bus_roles={"i": "common bus: couples the main and the auxiliary ring", "ii": "second bus: couples the main ring only"},
        lead_ratios=ratios,
        centres={"main": [0.0, 0.0], "aux": [round(x_a, DIGITS), round(y_a, DIGITS)]},
    )  # fmt: skip
    info = c.info
    info["source"] = SOURCE_OPTION_A if second_bus else SOURCE_REFERENCE
    info["second_bus"] = second_bus
    info["main_radius"], info["aux_radius"] = main_radius, aux_radius
    info["main_width"], info["aux_width"], info["bus_width"] = main_width, aux_width, bus_width
    info["main_centreline_length"] = round(2 * math.pi * main_radius, DIGITS)
    info["aux_centreline_length"] = round(2 * math.pi * aux_radius, DIGITS)
    info["aux_theta_deg"] = round(math.degrees(math.atan2(y_a, x_a)), DIGITS)
    info["bus_i_y"] = round(y_bi, DIGITS)
    if second_bus:
        info["second_bus_width"] = second_bus_width
        info["bus_ii_y"] = round(y_ii, DIGITS)
    info["bus_shape"] = (
        "straight horizontal buses; no pulley, no arc, no tilt"
        if pulley is None
        else "straight horizontal buses; bus i wraps the aux ring as a pulley"
    )
    if pulley is not None:
        info["aux_wrap_angle"], info["aux_bend_radius"] = aux_wrap_angle, aux_bend_radius
    info["fan_out"] = fan_out
    info["notes"] = NOT_DONE
    return c


@gf.cell
def create_victor_torres_device(
    main_radius: float = defaults.TORRES_DEV1["main_radius"],
    aux_radius: float = defaults.TORRES_DEV1["aux_radius"],
    main_width: float = defaults.TORRES_DEV1["main_width"],
    aux_width: float = defaults.TORRES_DEV1["aux_width"],
    gap_ring_ring: float = defaults.TORRES_DEV1["gap_ring_ring"],
    gap_main_bus: float = defaults.TORRES_DEV1["gap_main_bus"],
    gap_aux_bus: float = defaults.TORRES_DEV1["gap_aux_bus"],
    bus_width: float = defaults.TORRES_DEV1["bus_width"],
    *,
    bus: BusSettings = DEFAULT_BUS,
    heater: HeaterSettings = DEFAULT_HEATER,
    coupler: CouplerSettings = DEFAULT_COUPLER,
    crossing: CrossingSettings = DEFAULT_CROSSING,
    name: str = "",
    second_bus: bool = defaults.TORRES_DEV1["second_bus"],
    gap_second_bus: float | None = defaults.TORRES_DEV1["gap_second_bus"],
    second_bus_width: float | None = defaults.TORRES_DEV1["second_bus_width"],
    heater_main: bool = True,
    heater_aux: bool = True,
    heater_offsets: tuple[float, float] | None = None,
    fan_out: bool = True,
    heater_lead_direction_main: str = "up",
    heater_lead_direction_aux: str = "down",
    couplers: bool = True,
    label_prefix: str = "",
    placeholders: tuple = (),
    aux_wrap_angle: float | None = None,
    aux_bend_radius: float | None = None,
) -> gf.Component:
    """Main ring + auxiliary ring: the common bus i couples both rings, the second bus ii (default, owner) couples the main ring only.
    `second_bus=False` is the published reference topology (then pass gap_second_bus=None as well).

    Every geometric value is a required argument; `bus`, `heater`, `coupler` and `crossing` group the settings (no numeric defaults
    anywhere). Radii are centreline radii (um), gaps edge-to-edge. Both buses are straight and horizontal: bus i below the main ring,
    the aux ring between them on the +x side (its height follows from the aux-bus gap, its centre distance from the ring-ring gap,
    dx = sqrt(d^2 - dy^2); `aux_theta_deg` in the metadata); bus ii (option A) above the main ring. `name` is free text recorded in
    the metadata and never used for geometry. Ports: o_L_i, o_R_i (and o_L_ii, o_R_ii with a second bus), e_main_1/2, e_aux_1/2;
    `facet_port_y` in the metadata gives each facet port's y. Levels are the generic names of `layout/layers.py`.
    `placeholders` names arguments that are test values, recorded in metadata.
    `aux_wrap_angle` (degrees, with `aux_bend_radius`, the Euler transition radius): bus i wraps the aux ring concentrically over that
    angle (pulley, same bus width, `gap_aux_bus` edge to edge) instead of passing it straight; None keeps the straight bus.

    `heater_offsets` = (main, aux) inward offsets of the heater arcs; None computes them from the active constraints so that the two
    heaters keep the minimum spacing at the ring-ring tangent (ValueError if impossible); explicit values are used as given (tests).
    Heater leads cross a bus on the pad-metal level; with `fan_out` a lead that would cross closer to the coupling point than
    max(ring radius, keep-out) is moved away from it, without it that is an error.
    """
    rules = get_constraints()
    heater, coupler = resolve_heater(heater), resolve_coupler(coupler)
    second_width = bus_width if second_bus_width is None else second_bus_width
    _check_arguments(
        rules, (main_radius, aux_radius), (main_width, aux_width, bus_width), (gap_ring_ring, gap_main_bus, gap_aux_bus), bus,
        (heater_lead_direction_main, heater_lead_direction_aux), heater_offsets, second_bus, gap_second_bus, second_bus_width,
        aux_wrap_angle, aux_bend_radius,
    )  # fmt: skip
    return _torres_draw(
        gf.Component(),
        name, main_radius, aux_radius, main_width, aux_width, gap_ring_ring, gap_main_bus, gap_aux_bus, bus_width,
        second_bus, 0.0 if gap_second_bus is None else gap_second_bus, second_width, heater_main, heater_aux,
        bus, heater, coupler, crossing,
        None if heater_offsets is None else tuple(heater_offsets), fan_out,
        heater_lead_direction_main, heater_lead_direction_aux, couplers, label_prefix, tuple(placeholders),
        aux_wrap_angle, aux_bend_radius,
    )  # fmt: skip
