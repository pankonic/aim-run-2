"""Test structures of the test band: lines (straight-throughs, metal-crossing lines, loss meanders) and single rings.

Every line runs from a facet coupler on the left die edge to one on the right edge; rings are single-bus devices placed in rows by
`designs.rows`. All values are labeled: assumed unless a published or simulated source is named.
"""

import math

import gdsfactory as gf

from designs import sweeps
from designs.rows import DIE_WIDTH, SLOT_PITCH, _coupler_tip
from layout.assembly import straight_bus
from layout.constraints import effective_curve_edge, get_constraints
from layout.couplers import pulley_coupler
from layout.heaters import ring_heater
from layout.layers import levels
from layout.measure import snap
from layout.resonator import create_resonator

BUS_WIDTH = 1.8  # assumed value: bus width of the test lines and of the point-coupled test rings
PULLEY_BUS_WIDTH = (
    1.4  # simulated value: bus width of the NR pulley of Zhu Device 2 (designs/zhu.py)
)
PULLEY_SPACING = 1.0  # simulated value: pulley bus spacing of the NR pulley of Zhu Device 2
PULLEY_WRAPS = (34.5, 20.0)  # (design value of the NR pulley, shorter wrap), assumed value
INTRINSIC_GAP = 1.0  # assumed value: weak point coupling of the intrinsic-Q rings (spacing in um)
HEATER_RING_GAP = 0.8  # assumed value: point coupling of the heater-efficiency ring (spacing in um)
CALIBRATION_STEPS = (
    0.0,
    0.1,
)  # assumed value: calibration spacings above the smallest allowed gap (um)
RING_RADIUS = 225.726  # simulated value: NR radius of Zhu Device 2 for the 100 GHz target
RING_WIDTH = 1.8  # published value: Z p3 (NR width)
WIDE_RING = (
    227.936,
    3.4,
)  # (radius, width) of the NR of Zhu Device 3: simulated radius, published width Z p4
OVERHANG = 50.0  # assumed value: bus length beyond the ring
BEND_RADIUS = 60.0  # assumed value: Euler transition radius of the pulley buses
CROSSING_PITCH_EXTRA = 3.0  # assumed value: metal strip pitch above width plus space (um)
CROSSING_OVERSHOOT = 15.0  # assumed value: strip length beyond each bus edge (um)
MEANDER_AMPLITUDES = (
    130.0,
    380.0,
)  # assumed value: height of the teeth of the two loss meanders (um)
MEANDER_TEETH = 6  # assumed value: teeth per meander (the same bend count for both lengths)
MEANDER_FLAT = 40.0  # assumed value: flat top of a tooth (um)
MEANDER_CLEAR = 20.0  # assumed value: free height above a meander before the next line (um)
STRIP_COUNTS = (
    10,
    20,
)  # assumed value: metal crossings of the two crossing lines (plus the straight-through as zero)


def bus_ports(c: gf.Component, x0: float, x1: float, y: float, width: float) -> None:
    layer = gf.get_layer(levels()["wg"])
    c.add_port(
        "o_L_s", center=(x0, y), width=width, orientation=180, layer=layer, port_type="optical"
    )
    c.add_port(
        "o_R_s", center=(x1, y), width=width, orientation=0, layer=layer, port_type="optical"
    )


def ring_structure(
    kind: str,
    radius: float,
    width: float,
    spacing: float,
    bus_width: float,
    wrap: float | None = None,
    heater: bool = False,
) -> gf.Component:
    """One ring with a straight bus below it (single bus, ports o_L_s and o_R_s at the bus ends)."""
    wg = levels()["wg"]
    outer = radius + width / 2
    c = gf.Component()
    ring = create_resonator(kind="ring", radius=radius, width=width, straight_length=0.0, layer=wg)
    x0, x1 = -outer - OVERHANG, outer + OVERHANG
    if kind == "point":
        cy = snap(bus_width / 2 + spacing + outer)
        straight_bus(c, x0, x1, 0.0, bus_width, wg)
    else:
        pulley = pulley_coupler(radius, width, bus_width, spacing, wrap, outer, BEND_RADIUS, wg)
        cy = snap(float(pulley.ports["o1"].dcenter[1]))
        ref = c << pulley
        ref.dmirror_y()
        ref.dmove((0, cy))
        straight_bus(c, x0, float(ref.ports["o1"].dcenter[0]), 0.0, bus_width, wg)
        straight_bus(c, float(ref.ports["o2"].dcenter[0]), x1, 0.0, bus_width, wg)
    (c << ring).dmove((0, cy))
    if heater:
        hl = {k: levels()[k] for k in ("heater", "via", "line", "opening")}
        h = c << ring_heater(layers=hl, radius=radius, ring_width=width, lead_direction="up")
        h.dmove((0, cy))
        for port in h.ports:
            c.add_port(name=f"e_{port.name}", port=port)
    bus_ports(c, x0, x1, 0.0, bus_width)
    return c


def calibration_set() -> list[tuple[str, dict]]:
    """The single-ring structures: 2 intrinsic-Q rings, 5 coupling-calibration rings, 1 heater-efficiency ring (name, arguments)."""
    floor = sweeps.smallest_allowed_gap()
    out = [
        (
            "intrinsic_1p8",
            {
                "kind": "point",
                "radius": RING_RADIUS,
                "width": RING_WIDTH,
                "spacing": INTRINSIC_GAP,
                "bus_width": BUS_WIDTH,
            },
        ),
        (
            "intrinsic_3p4",
            {
                "kind": "point",
                "radius": WIDE_RING[0],
                "width": WIDE_RING[1],
                "spacing": INTRINSIC_GAP,
                "bus_width": BUS_WIDTH,
            },
        ),
    ]
    for step in CALIBRATION_STEPS:
        out.append(
            (
                f"point_{step}",
                {
                    "kind": "point",
                    "radius": RING_RADIUS,
                    "width": RING_WIDTH,
                    "spacing": round(floor + step, 3),
                    "bus_width": BUS_WIDTH,
                },
            )
        )
    for wrap in PULLEY_WRAPS:
        out.append(
            (
                f"pulley_{wrap}",
                {
                    "kind": "pulley",
                    "radius": RING_RADIUS,
                    "width": RING_WIDTH,
                    "spacing": PULLEY_SPACING,
                    "bus_width": PULLEY_BUS_WIDTH,
                    "wrap": wrap,
                },
            )
        )
    out.append(
        (
            "heater",
            {
                "kind": "point",
                "radius": RING_RADIUS,
                "width": RING_WIDTH,
                "spacing": HEATER_RING_GAP,
                "bus_width": BUS_WIDTH,
                "heater": True,
            },
        )
    )
    return out


def line_blocks_spec() -> list[dict]:
    """Straight-throughs, metal-crossing lines and loss meanders as lines from the left to the right facet."""
    lines = [{"name": f"straight_{i + 1}", "kind": "straight"} for i in range(2)]
    lines += [{"name": f"crossings_{n}", "kind": "crossings", "count": n} for n in STRIP_COUNTS]
    lines += [
        {"name": f"loss_{int(a)}", "kind": "meander", "amplitude": a} for a in MEANDER_AMPLITUDES
    ]
    return lines


def metal_strips(c: gf.Component, x_centre: float, y: float, count: int) -> None:
    """`count` pad-metal strips across the bus at height y (representative metal crossings, no vias)."""
    rules = get_constraints()
    width = max(rules.line_min_width, 2 * rules.line_min_space)
    length = BUS_WIDTH + 2 * CROSSING_OVERSHOOT
    if width * length < rules.line_min_area:
        length = rules.line_min_area / width
    pitch = width + rules.line_min_space + CROSSING_PITCH_EXTRA
    layer = gf.get_layer(levels()["line"])
    x = x_centre - (count - 1) * pitch / 2
    for _ in range(count):
        c.add_polygon(
            [
                (x - width / 2, y - length / 2),
                (x + width / 2, y - length / 2),
                (x + width / 2, y + length / 2),
                (x - width / 2, y + length / 2),
            ],
            layer=layer,
        )
        x += pitch


def meander(amplitude: float, x0: float, x1: float, y0: float) -> gf.Component:
    """Square-wave loss line from x0 to x1 at baseline y0: flat run, `MEANDER_TEETH` teeth of the given height, flat run (same bend count for every height)."""
    wg = levels()["wg"]
    radius = BEND_RADIUS
    step = effective_curve_edge()
    npts = math.ceil(math.pi * radius / 2 / step) + 1
    left = gf.path.euler(radius=radius, angle=90, use_eff=True, npoints=npts)
    right = gf.path.euler(radius=radius, angle=-90, use_eff=True, npoints=npts)
    leg = amplitude - 2 * radius
    if leg < 0:
        raise ValueError("the meander amplitude is below two bend radii")
    tooth = (
        left
        + gf.path.straight(length=leg)
        + right
        + gf.path.straight(length=MEANDER_FLAT)
        + right
        + gf.path.straight(length=leg)
        + left
    )
    tooth_span = 4 * radius + MEANDER_FLAT
    flat = ((x1 - x0) - MEANDER_TEETH * tooth_span) / 2
    if flat <= 0:
        raise ValueError("the meander teeth do not fit between the facets")
    path = gf.path.straight(length=flat)
    for _ in range(MEANDER_TEETH):
        path = path + tooth
    path = path + gf.path.straight(length=flat)
    xs = gf.cross_section.cross_section(width=BUS_WIDTH, layer=wg)
    c = gf.Component()
    (c << path.extrude(xs)).dmove((x0, y0))
    return c


def lines_component(lines: list[dict]) -> tuple[gf.Component, list[dict]]:
    """Stack the lines at the slot pitch (a meander takes the whole slot rows its teeth reach); returns the component and line records."""
    tip = _coupler_tip()
    x0, x1 = tip, DIE_WIDTH - tip
    wg = levels()["wg"]
    c = gf.Component()
    records, y = [], 0.0
    for spec in lines:
        if spec["kind"] == "meander":
            c << meander(spec["amplitude"], x0, x1, y)
            records.append({**spec, "y_left": y, "y_right": y})
            y += math.ceil((spec["amplitude"] + MEANDER_CLEAR) / SLOT_PITCH) * SLOT_PITCH
            continue
        straight_bus(c, x0, x1, y, BUS_WIDTH, wg)
        if spec["kind"] == "crossings":
            metal_strips(c, DIE_WIDTH / 2, y, spec["count"])
        records.append({**spec, "y_left": y, "y_right": y})
        y += SLOT_PITCH
    return c, records
