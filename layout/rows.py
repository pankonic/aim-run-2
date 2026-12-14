"""Rows of devices on the die: one row is N devices side by side with every bus routed to its own facet coupler.

A row is N devices side by side; the routes of every device end at facet couplers on the left and right die edges (slot pitch: one parameter of the die),
planned by `layout.routing` (left facet through the channel above the devices, right facet through the channel below, no crossings).
The functions here build a row from device components and check it on the polygons.
"""

import math
from dataclasses import dataclass

import gdsfactory as gf
import klayout.db as kdb

from configs import load
from layout import defaults
from layout.constraints import get_constraints
from layout.couplers import edge_coupler
from layout.gds_io import write_gds
from layout.layers import levels
from layout.routing import (
    RouteSettings,
    RowDevice,
    bundle_slots,
    draw_routes,
    gap_needed,
    mirror_devices,
    plan_left,
    window_slots,
)

VALUES = load("defaults")["die"]
DIE_WIDTH = VALUES["die_width"]
DIE_HEIGHT = VALUES["die_height"]
SLOT_PITCH = VALUES[
    "slot_pitch"
]  # facet pitch of a standard fiber array (um); a die variant may set its own pitch
ROUTE_GRID = VALUES["route_grid"]  # grid to which the lane pitch is rounded up (um)
LANE_BUS_WIDTH = defaults.EDGE_COUPLER["bus_width"]  # assumed value: widest bus a lane carries (um)
DIAGONAL = math.sqrt(2)  # neighbouring routes at a corner are offset along the diagonal


def lane_pitch() -> float:
    """Pitch of the lanes and columns: the widest bus plus the recommended waveguide spacing of the active PDK, along the diagonal, rounded
    up to `ROUTE_GRID`. Computed at run time, so no rule value is written here."""
    needed = (LANE_BUS_WIDTH + get_constraints().wg_rec_space) * DIAGONAL
    return math.ceil(needed / ROUTE_GRID) * ROUTE_GRID


def routes(
    slot_pitch: float = SLOT_PITCH, radius: float | None = None, stub: float | None = None
) -> RouteSettings:
    """The route settings of a die with facet pitch `slot_pitch` (the active PDK must be set: the lane pitch follows from its constraints).
    `radius` and `stub` (bend radius and straight stub of a route) default to the shared values of the die configuration."""
    pitch = lane_pitch()
    return RouteSettings(
        radius=VALUES["route_radius"] if radius is None else radius,
        stub=VALUES["route_stub"] if stub is None else stub,
        clearance=VALUES["route_clearance"],
        lane_pitch=pitch,
        column_pitch=pitch,
        fan_margin=VALUES["route_fan_margin"],
        slot_pitch=slot_pitch,
        cross_section="waveguide",
    )


LABEL_CLEAR = VALUES[
    "label_clear"
]  # free distance between the printed label text and the next coupler axis (um)
ONE_BUS_LEGS = (
    3  # column pitches between the vertical legs in the gap next to a one-bus device (structural)
)
TEXT_ROWS = 5  # printed characters are five pixels high


def label_style(pitch: float) -> tuple[float, float]:
    """(pixel size, offset of the text above the coupler axis) of the printed labels for a facet pitch: the normal text when it clears the
    next coupler, otherwise smaller text centred between two couplers."""
    pixel, offset = defaults.EDGE_COUPLER["text_pixel"], defaults.EDGE_COUPLER["text_offset"]
    if offset + TEXT_ROWS * pixel + LABEL_CLEAR <= pitch:
        return pixel, offset
    pixel = defaults.EDGE_COUPLER["text_pixel_tight"]
    return pixel, (pitch - TEXT_ROWS * pixel) / 2


def label_kwargs(pitch: float) -> dict:
    """Arguments of `edge_coupler` for the printed text; empty when the normal text fits (the normal cells keep their names)."""
    pixel, offset = label_style(pitch)
    normal = (defaults.EDGE_COUPLER["text_pixel"], defaults.EDGE_COUPLER["text_offset"])
    return {} if (pixel, offset) == normal else {"text_pixel": pixel, "text_offset": offset}


GAP_MARGIN = VALUES["gap_margin"]  # extra distance between neighbouring devices


@dataclass(frozen=True)
class RowFamily:
    """What a family of devices needs from the row builder: its port names and how many components it has."""

    top: (
        str | None
    )  # bus above the rings: the one that leaves through the channel above (None: no such bus)
    bottom: str | None
    parts: int  # connected waveguide parts per device (buses and rings)

    @property
    def ports(self) -> int:
        """Ports per device on one side."""
        return (self.top is not None) + (self.bottom is not None)

    @property
    def lowest(self) -> str:
        """The port that gets the lowest slot of the device nearest a facet."""
        return self.bottom if self.bottom is not None else self.top


TORRES_DUAL = RowFamily(top="ii", bottom="i", parts=4)  # two buses, main and auxiliary ring
ZHU_DUAL = RowFamily(top="i", bottom="ii", parts=4)  # two buses, RC and NR


def legs_between_devices(family: RowFamily) -> int:
    """Column pitches between the vertical legs in a gap: one more than the number of ports per device on both sides, minus one."""
    return ONE_BUS_LEGS if family.ports == 2 else 1


def device_gap(rs: RouteSettings, family: RowFamily, margin: float = GAP_MARGIN) -> float:
    """Least distance between two neighbouring device bodies."""
    return gap_needed(rs, margin, legs_between_devices(family))


def build_row(
    devices: list[gf.Component],
    family: RowFamily,
    rs: RouteSettings | None = None,
    gap: float | None = None,
    name: str = "row",
    label_of=None,
    on_grid: bool = False,
    bundle: bool = False,
    pitch: float = SLOT_PITCH,
    label_layer: str | None = "LABEL",
    coupler_length: float | None = None,
):
    """Place `devices` (bodies without facet couplers, left to right) centred on the die, route them, return (component, records, row devices).

    Facet couplers are matched to the width of each bus. `label_of(device index, port name, side)` gives the label text of a coupler
    (None: no label); `label_layer` None draws the printed text only, without a text record. With `bundle` the routes leave as a bundle (see `layout.routing.bundle_slots`): the nearest device goes straight into its
    coupler, every other route is an L of two bends; the row is moved so that the nearest device's top bus lies on the slot grid. With `on_grid` every slot is a multiple of the slot pitch in the row frame. Each record carries its label, side, slot height and port.
    """
    rs = rs or routes(pitch)
    n = len(devices)
    style = label_kwargs(rs.slot_pitch)
    if gap is None:
        gap = device_gap(rs, family)
    widths = [d.dbbox().width() for d in devices]
    between = n - 1
    total = sum(widths) + between * gap
    c = gf.Component(name)
    refs, row_devices = [], []
    x = DIE_WIDTH / 2 - total / 2
    shift_y = 0.0
    if bundle:
        port_y = float(devices[0].ports[f"o_L_{family.top or family.bottom}"].dcenter[1])
        shift_y = (-port_y) % rs.slot_pitch
    elif on_grid:  # move the row up so that the lowest slot of the left facet lies exactly two bend radii below the nearest device's port
        port_y = float(devices[0].ports[f"o_L_{family.lowest}"].dcenter[1])
        shift_y = (-(port_y - 2 * rs.radius)) % rs.slot_pitch
    for dev in devices:
        bb = dev.dbbox()
        ref = c << dev
        ref.dmove((x - bb.left, shift_y))
        refs.append(ref)
        ports = {
            p.name: (float(p.dcenter[0]), float(p.dcenter[1]))
            for p in ref.ports
            if p.name.startswith("o_")
        }
        b = ref.dbbox()
        row_devices.append(RowDevice(b.left, b.right, b.top, b.bottom, ports))
        x += bb.width() + gap
    per = family.ports
    left_port, right_port = (
        f"o_L_{family.lowest}",
        f"o_R_{family.top if family.top else family.bottom}",
    )
    tip = _coupler_tip(coupler_length)
    mirrored = mirror_devices(row_devices, DIE_WIDTH)
    ltop = f"o_L_{family.top}" if family.top else None
    lbottom = f"o_L_{family.bottom}" if family.bottom else None
    mtop = f"o_R_{family.bottom}" if family.bottom else None
    mbottom = f"o_R_{family.top}" if family.top else None
    if bundle:
        lslots = bundle_slots(
            row_devices, ltop, lbottom, rs.slot_pitch, rs.clearance, 2 * rs.radius
        )
        mslots = bundle_slots(mirrored, mtop, mbottom, rs.slot_pitch, rs.clearance, 2 * rs.radius)
    else:
        lslots = window_slots(
            per * n, 0.0, rs.slot_pitch, row_devices[0].ports[left_port][1], 2 * rs.radius, on_grid
        )
        mslots = window_slots(
            per * n,
            0.0,
            rs.slot_pitch,
            -row_devices[-1].ports[right_port][1],
            2 * rs.radius,
            on_grid,
        )
    lplan = plan_left(row_devices, ltop, lbottom, lslots, tip, rs, midway=bundle)
    mplan = plan_left(mirrored, mtop, mbottom, mslots, tip, rs, midway=bundle)
    records = []
    for side, plan, port_of in (
        ("left", lplan, lambda r: refs[r["index"]].ports[r["port"]]),
        ("right", mplan, lambda r: refs[n - 1 - r["index"]].ports[r["port"]]),
    ):
        targets = {}
        for r in plan:
            src = port_of(r)
            index = r["index"] if side == "left" else n - 1 - r["index"]
            label = label_of(index, r["port"], side) if label_of else ""
            ec = edge_coupler(
                "WG",
                bus_width=float(src.dwidth),
                side=side,
                label=label,
                label_layer=label_layer if label else None,
                **style,
                **({} if coupler_length is None else {"length": coupler_length}),
            )
            ref = c << ec
            y = r["slot_y"] if side == "left" else -r["slot_y"]
            ref.dmove((0 if side == "left" else DIE_WIDTH, y))
            targets[id(r)] = ref.ports["o1"]
            r["label"] = label
        transform = (lambda p: p) if side == "left" else (lambda p: (DIE_WIDTH - p[0], -p[1]))
        drawn = draw_routes(
            c, plan, port_of, lambda r, t=targets: t[id(r)], rs, transform=transform
        )
        for rec, r in zip(drawn, plan, strict=True):
            rec["side"] = side
            rec["label"] = r["label"]
            rec["device"] = r["index"] if side == "left" else n - 1 - r["index"]
        records += drawn
    return c, records, row_devices


def _coupler_tip(length: float | None = None) -> float:
    """Distance of the bus end of the facet coupler from the facet edge (read from the cell, um); `length`: taper length (None: default)."""
    kwargs = {} if length is None else {"length": length}
    return float(edge_coupler("WG", side="left", **kwargs).ports["o1"].dcenter[0])


def check_row(c: gf.Component, n: int, family: RowFamily, path: str) -> dict:
    """Read the row back: waveguide parts (a crossing or an overlap merges parts) and spacing violations."""
    write_gds(c, path)
    ly = kdb.Layout()
    ly.read(path)
    region = kdb.Region(ly.top_cell().begin_shapes_rec(ly.layer(*levels()["wg"]))).merged()
    pairs = region.space_check(round(get_constraints().wg_min_space / ly.dbu))
    return {
        "parts": region.count(),
        "expected_parts": family.parts * n,
        "space_violations": pairs.count(),
    }
