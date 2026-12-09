"""Rows of devices on the die: how many devices fit in one row with every bus routed to its own facet coupler.

A row is N devices side by side; the routes of every device end at facet couplers on the left and right die edges (127 um slot pitch),
planned by `layout.routing` (left facet through the channel above the devices, right facet through the channel below, no crossings).
The functions here build a row from device components, check it on the polygons, and report the capacity.
"""

from dataclasses import dataclass

import gdsfactory as gf
import klayout.db as kdb

from designs.common import write_gds
from layout.constraints import get_constraints
from layout.couplers import edge_coupler
from layout.layers import levels
from layout.routing import (
    RouteSettings,
    RowDevice,
    draw_routes,
    gap_needed,
    mirror_devices,
    plan_left,
    window_slots,
)

DIE_WIDTH = 6000.0  # owner value: proposed die width (um)
DIE_HEIGHT = 8500.0  # owner value: proposed die height (um)
SLOT_PITCH = 127.0  # owner value: facet pitch (um)
ROUTES = RouteSettings(
    radius=60.0,  # assumed value: bend radius of the routes
    stub=60.0,  # assumed value
    clearance=40.0,  # assumed value: larger than the probe keep-out around the pads
    lane_pitch=12.0,  # assumed value
    column_pitch=12.0,  # assumed value
    fan_margin=130.0,  # assumed value
    slot_pitch=SLOT_PITCH,
    cross_section="waveguide",
)
GAP_MARGIN = 20.0  # assumed value: extra distance between neighbouring devices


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
TORRES_SINGLE = RowFamily(
    top=None, bottom="i", parts=3
)  # paper reference: one bus, main and auxiliary ring
ZHU_DUAL = RowFamily(top="i", bottom="ii", parts=4)  # two buses, RC and NR
RING_SINGLE = RowFamily(top="s", bottom=None, parts=2)  # test ring: one bus and the ring


def legs_between_devices(family: RowFamily) -> int:
    """Column pitches between the vertical legs in a gap: one more than the number of ports per device on both sides, minus one."""
    return 3 if family.ports == 2 else 1


def device_gap(rs: RouteSettings, family: RowFamily, margin: float = GAP_MARGIN) -> float:
    """Least distance between two neighbouring device bodies."""
    return gap_needed(rs, margin, legs_between_devices(family))


def build_row(
    devices: list[gf.Component],
    family: RowFamily,
    rs: RouteSettings = ROUTES,
    gap: float | None = None,
    name: str = "row",
    label_of=None,
    on_grid: bool = False,
):
    """Place `devices` (bodies without facet couplers, left to right) centred on the die, route them, return (component, records, row devices).

    Facet couplers are matched to the width of each bus. `label_of(device index, port name, side)` gives the label text of a coupler
    (None: no label). With `on_grid` every slot is a multiple of the slot pitch in the row frame. Each record carries its label, side, slot height and port.
    """
    n = len(devices)
    if gap is None:
        gap = device_gap(rs, family)
    widths = [d.dbbox().width() for d in devices]
    between = n - 1
    total = sum(widths) + between * gap
    c = gf.Component(name)
    refs, row_devices = [], []
    x = DIE_WIDTH / 2 - total / 2
    for dev in devices:
        bb = dev.dbbox()
        ref = c << dev
        ref.dmove((x - bb.left, 0))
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
    lslots = window_slots(
        per * n, 0.0, rs.slot_pitch, row_devices[0].ports[left_port][1], 2 * rs.radius, on_grid
    )
    mslots = window_slots(
        per * n, 0.0, rs.slot_pitch, -row_devices[-1].ports[right_port][1], 2 * rs.radius, on_grid
    )
    tip = _coupler_tip()
    mirrored = mirror_devices(row_devices, DIE_WIDTH)
    lplan = plan_left(
        row_devices,
        f"o_L_{family.top}" if family.top else None,
        f"o_L_{family.bottom}" if family.bottom else None,
        lslots,
        tip,
        rs,
    )
    mplan = plan_left(
        mirrored,
        f"o_R_{family.bottom}" if family.bottom else None,
        f"o_R_{family.top}" if family.top else None,
        mslots,
        tip,
        rs,
    )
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
                label_layer="LABEL" if label else None,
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


def _coupler_tip() -> float:
    """Distance of the bus end of the facet coupler from the facet edge (read from the cell, um)."""
    return float(edge_coupler("WG", side="left").ports["o1"].dcenter[0])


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


def summarize(
    c: gf.Component,
    records: list[dict],
    check: dict,
    row_devices: list[RowDevice],
    slot_pitch: float,
) -> dict:
    ys = [y for r in records for _, y in r["waypoints"]]
    top = max([d.y_top for d in row_devices] + ys)
    bottom = min([d.y_bottom for d in row_devices] + ys)
    return {
        "band_um": round(top - bottom, 1),
        "slot_window_um": round((len(records) // 2) * slot_pitch, 1),
        "row_pitch_um": round(max(top - bottom, (len(records) // 2) * slot_pitch), 1),
        "ok": check["parts"] == check["expected_parts"] and check["space_violations"] == 0,
        "height_um": round(c.dbbox().height(), 1),
        "routes": len(records),
        "total_route_um": round(sum(r["length_um"] for r in records)),
        "longest_route_um": round(max(r["length_um"] for r in records)),
        "bends": sum(r["bends"] for r in records),
        **check,
    }


def study(
    label: str,
    family: RowFamily,
    make_device,
    gaps_for,
    out_dir,
    n_limit: int = 10,
    rs: RouteSettings = ROUTES,
    margin: float = GAP_MARGIN,
):
    """Row capacity of one family: N = 1, 2, ... until a row fails; one record per N (reasons for failures, never silent).

    `make_device(ring_gap)` returns the body of one device; `gaps_for(n)` the ring-ring spacings of an N-device row.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    records = []
    for n in range(1, n_limit + 1):
        gaps = gaps_for(n)
        rec = {
            "family": label,
            "n": n,
            "ring_ring_um": gaps,
            "device_gap_um": device_gap(rs, family, margin),
        }
        try:
            devices = [make_device(g) for g in gaps]
            c, routes, row_devices = build_row(
                devices,
                family,
                rs,
                device_gap(rs, family, margin),
                name=f"row_{label}_{n}",
                on_grid=True,
            )
            check = check_row(c, n, family, str(out_dir / f"row_{label}_{n}.gds"))
            rec.update(summarize(c, routes, check, row_devices, rs.slot_pitch))
        except Exception as err:  # noqa: BLE001  a failed row is a result, with its reason (router errors have several types)
            rec.update({"ok": False, "reason": f"{type(err).__name__}: {str(err)[:160]}"})
        if not rec.get("ok") and "reason" not in rec:
            rec["reason"] = (
                f"parts {rec['parts']} of {rec['expected_parts']}, spacing violations {rec['space_violations']}"
            )
        records.append(rec)
        if not rec["ok"]:
            break
    return records
