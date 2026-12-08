"""Rows of devices on the die: how many devices fit in one row with every bus routed to its own facet coupler.

A row is N devices side by side; the routes of every device end at facet couplers on the left and right die edges (127 um slot pitch),
planned by `layout.routing` (left facet through the channel above the devices, right facet through the channel below, no crossings).
The functions here build a row from device components, check it on the polygons, and report the capacity.
"""

from dataclasses import dataclass

import gdsfactory as gf
import klayout.db as kdb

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
COUPLER_END = 310.0  # assumed value: distance of the coupler bus end from the facet edge (taper plus access, um)
ROUTES = RouteSettings(
    radius=60.0,  # assumed value: bend radius of the routes
    stub=60.0,  # assumed value
    clearance=20.0,  # assumed value
    lane_pitch=12.0,  # assumed value
    column_pitch=12.0,  # assumed value
    fan_margin=130.0,  # assumed value
    slot_pitch=SLOT_PITCH,
    cross_section="waveguide",
)
GAP_MARGIN = 20.0  # assumed value: extra distance between neighbouring devices
JUNCTION_CLEAR = 320.0  # assumed value: facet-coupler junctions are not part of the spacing check


@dataclass(frozen=True)
class RowFamily:
    """What a family of devices needs from the row builder: its port names and how many components it has."""

    top: str  # bus name above the rings (the one that leaves through the channel above)
    bottom: str
    parts: int  # connected waveguide parts per device (buses and rings)


def build_row(
    devices: list[gf.Component],
    family: RowFamily,
    rs: RouteSettings = ROUTES,
    gap: float | None = None,
    name: str = "row",
):
    """Place `devices` (bodies without facet couplers, left to right) centred on the die, route them, return (component, records, row devices)."""
    n = len(devices)
    if gap is None:
        gap = gap_needed(rs, GAP_MARGIN)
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
    left_bottom = row_devices[0].ports[f"o_L_{family.bottom}"][1]
    right_top = row_devices[-1].ports[f"o_R_{family.top}"][1]
    lslots = window_slots(2 * n, 0.0, rs.slot_pitch, left_bottom, 2 * rs.radius)
    mslots = window_slots(
        2 * n, 0.0, rs.slot_pitch, -right_top, 2 * rs.radius
    )  # the right facet in the mirrored frame
    rslots = [-y for y in mslots]
    ec_left, ec_right = edge_coupler("WG", side="left"), edge_coupler("WG", side="right")
    left = {round(y, 3): c << ec_left for y in lslots}
    right = {round(y, 3): c << ec_right for y in rslots}
    for y, ref in left.items():
        ref.dmove((0, y))
    for y, ref in right.items():
        ref.dmove((DIE_WIDTH, y))
    records = []
    plan = plan_left(
        row_devices, f"o_L_{family.top}", f"o_L_{family.bottom}", lslots, COUPLER_END, rs
    )
    records += draw_routes(
        c,
        plan,
        lambda r: refs[r["index"]].ports[r["port"]],
        lambda r: left[round(r["slot_y"], 3)].ports["o1"],
        rs,
    )
    mirrored = mirror_devices(row_devices, DIE_WIDTH)
    mplan = plan_left(
        mirrored, f"o_R_{family.bottom}", f"o_R_{family.top}", [-y for y in rslots], COUPLER_END, rs
    )
    records += draw_routes(
        c,
        mplan,
        lambda r: refs[n - 1 - r["index"]].ports[r["port"]],
        lambda r: right[round(-r["slot_y"], 3)].ports["o1"],
        rs,
        transform=lambda p: (DIE_WIDTH - p[0], -p[1]),
    )
    return c, records, row_devices


def check_row(c: gf.Component, n: int, family: RowFamily, path: str) -> dict:
    """Read the row back: waveguide parts (a crossing or an overlap merges parts) and spacing violations away from the couplers."""
    c.write_gds(path)
    ly = kdb.Layout()
    ly.read(path)
    region = kdb.Region(ly.top_cell().begin_shapes_rec(ly.layer(*levels()["wg"]))).merged()
    pairs = region.space_check(round(get_constraints().wg_min_space / ly.dbu))
    inner = [
        e
        for e in pairs.each()
        if JUNCTION_CLEAR < e.bbox().center().x * ly.dbu < DIE_WIDTH - JUNCTION_CLEAR
    ]
    return {
        "parts": region.count(),
        "expected_parts": family.parts * n,
        "space_violations": len(inner),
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
    n = len(row_devices)
    return {
        "band_um": round(top - bottom, 1),
        "slot_window_um": round(2 * n * slot_pitch, 1),
        "row_pitch_um": round(max(top - bottom, 2 * n * slot_pitch), 1),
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
            "device_gap_um": gap_needed(rs, margin),
        }
        try:
            devices = [make_device(g) for g in gaps]
            c, routes, row_devices = build_row(
                devices, family, rs, gap_needed(rs, margin), name=f"row_{label}_{n}"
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
