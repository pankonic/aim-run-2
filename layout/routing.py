"""Row routing: every bus end of a row of two-bus devices goes to its own facet coupler, without crossings (native `route_single`).

A row holds devices side by side; each device has a top bus and a bottom bus with an end on each side. All routes to the left facet
leave through the channel above the devices, all routes to the right facet through the channel below, so the two directions never share
a channel (two opposite nested families in one channel must cross). The device nearest a facet connects with plain S-bends; the other
devices pass through the gaps between the devices and then follow nested lanes, so no two routes cross. The right side is planned in
the mirror image (x and y reversed) with the same planner. Every number is an argument; the planner returns waypoints and metrics, and
`draw_routes` draws them with `route_single`.
"""

import math
from dataclasses import dataclass
from itertools import pairwise

import gdsfactory as gf

DIGITS = 3  # rounding of the metrics (um)
LEG_EPS = 1e-6  # floating-point slack when comparing leg lengths (um)
LEG_PITCHES = 3  # column pitches between the four vertical legs in the gap between two devices


@dataclass(frozen=True)
class RouteSettings:
    """Geometry of the routes (um); no defaults."""

    radius: float  # bend radius of the routes
    stub: float  # straight run from a device port before the first bend
    clearance: float  # distance of the first lane from the device bodies
    lane_pitch: float  # vertical pitch of the lanes
    column_pitch: float  # horizontal pitch of the vertical legs
    fan_margin: float  # distance between the facet end of the coupler and the first vertical leg
    slot_pitch: float  # facet slot pitch
    cross_section: str


@dataclass(frozen=True)
class RowDevice:
    """One device of the row: port positions and body extents in the die frame (um)."""

    x_left: float
    x_right: float
    y_top: float
    y_bottom: float
    ports: dict  # name -> (x, y)


def gap_needed(rs: RouteSettings, margin: float, pitches: int = LEG_PITCHES) -> float:
    """Least distance between two neighbouring device bodies: two stubs, the column pitches between the vertical legs and a margin."""
    return 2 * rs.stub + pitches * rs.column_pitch + margin


def window_slots(
    n_routes: int,
    y_centre: float,
    pitch: float,
    y_bottom_port: float,
    min_leg: float,
    on_grid: bool = False,
) -> list[float]:
    """Slot heights of one facet from the top down for `n_routes` routes.

    Without `on_grid` the window is centred on `y_centre`; the lowest slot belongs to the bottom port of the device nearest the facet: it
    is straight (no bend) when the centred window starts within two bend radii of that port, and otherwise the window starts at the
    centred position (an S-bend of at least two radii).
    With `on_grid` the slots are multiples of `pitch` (a common grid for every block of a die) and the window is anchored: its lowest slot is
    the highest grid line at least two bend radii below that port, so the slots above it can lie above the lanes (routes of two bends).
    """
    first = y_centre - (n_routes - 1) * pitch / 2
    if on_grid:
        first = math.floor((y_bottom_port - min_leg) / pitch + LEG_EPS) * pitch
    elif first > y_bottom_port - min_leg:
        first = y_bottom_port
    return [first + (n_routes - 1 - i) * pitch for i in range(n_routes)]


def bundle_slots(devs, top_name, bottom_name, pitch, clearance, min_leg):
    """Slot heights from the top down for a bundle: every device beyond the nearest one gets a slot above the lanes, so each of its routes is
    an L (two bends), and the nearest device gets slots at its own port heights: straight when the port lies on the slot grid, otherwise
    the highest grid line at least two bend radii below the port (a long S). Slots are multiples of `pitch`.
    """
    active = [name for name in (top_name, bottom_name) if name is not None]
    per = len(active)
    near = []
    for name in active:  # top first
        py = devs[0].ports[name][1]
        on_grid = abs(py / pitch - round(py / pitch)) * pitch < LEG_EPS
        near.append(py if on_grid else math.floor((py - min_leg) / pitch + LEG_EPS) * pitch)
    if per == 2 and near[0] <= near[1]:  # keep the order top above bottom
        near[0] = near[1] + pitch
    y_top = max(d.y_top for d in devs)
    port_top = max(d.ports[name][1] for d in devs for name in active)
    first = math.ceil(max(y_top + clearance, port_top + min_leg) / pitch - LEG_EPS) * pitch
    far = [first + i * pitch for i in range(per * (len(devs) - 1))]
    return [*reversed(far), *near]


def plan_left(devs, top_name, bottom_name, slots, tip_x, rs: RouteSettings, midway=False):
    """Plan the routes to a facet on the left of `devs` (ordered from the facet outward).

    With `midway` the descent columns of the nearest device lie halfway between the coupler and the device, so no route runs a short stub into
    the coupler before a bend.
    `slots` lists the facet slot heights from the top down for the routes [top of the farthest device, bottom of the farthest device,
    ..., top of the nearest device, bottom of the nearest device]. Returns one dict per route with the waypoints (empty for a plain S).
    """
    n = len(devs)
    active = [
        (name, flag) for name, flag in ((top_name, True), (bottom_name, False)) if name is not None
    ]
    per = len(
        active
    )  # ports per device on this side: 2 for a two-bus device, 1 for a single-bus device
    if per == 0 or len(slots) != per * n:
        raise ValueError("a facet needs one slot per port")
    min_leg = 2 * rs.radius
    y_top = max(d.y_top for d in devs)
    routes = []
    lane_last = None
    entries = []
    m = 0
    for k in range(
        1, n
    ):  # lane order from the devices outward: bottom port of k, top port of k, then k + 1 ...
        for name, flag in reversed(active):
            entries.append((k, name, m))
            m += 1
    lanes = {}
    kinds = {}
    for k, name, m in entries:
        slot = slots[_slot_index(n, k, name == top_name, per)]
        port_y = devs[k].ports[name][1]
        lane = y_top + rs.clearance + m * rs.lane_pitch
        lane = max(lane, port_y + min_leg)
        if lane_last is not None:
            lane = max(lane, lane_last + rs.lane_pitch)
        if slot >= lane:  # the slot is above the lane: the lane is the slot, an L route (two bends)
            lane = slot
            kinds[(k, name)] = "L"
        elif 0 < lane - slot < min_leg:  # the slot is just below the lane: move the lane up
            lane = slot + min_leg
            kinds[(k, name)] = "U"
        else:
            kinds[(k, name)] = "U"
        lanes[(k, name)] = lane
        lane_last = lane
    u_entries = [(k, name) for k, name, _ in entries if kinds[(k, name)] == "U"]
    below = [
        key
        for key in u_entries
        if slots[_slot_index(n, key[0], key[1] == top_name, per)] < lanes[key]
    ]
    above = [key for key in u_entries if key not in below]
    columns = {}
    x0 = tip_x + rs.fan_margin
    for rank, key in enumerate(reversed(below)):  # the outermost lane goes closest to the facet
        columns[key] = x0 + rank * rs.column_pitch
    x1 = x0 + (len(below) + 1) * rs.column_pitch
    for rank, key in enumerate(above):
        columns[key] = x1 + rank * rs.column_pitch
    x_s = (
        x1 + (len(above) + 1) * rs.column_pitch
    )  # descent columns of the nearest device, east of every other leg
    if midway:
        x_s = max(x_s, (tip_x + devs[0].x_left) / 2 - rs.column_pitch / 2)
    for k, dev in enumerate(devs):
        for name, is_top in active:
            px, py = dev.ports[name]
            slot = slots[_slot_index(n, k, is_top, per)]
            if k == 0:
                if abs(slot - py) < LEG_EPS:
                    pts = []
                elif (
                    py - slot >= min_leg
                ):  # the top port descends one column further from the facet than the bottom port
                    col = x_s + (0.0 if is_top or per == 1 else rs.column_pitch)
                    pts = [(col, py), (col, slot)]
                else:
                    raise ValueError(
                        f"the nearest device's port {name} needs a descent of at least {min_leg} um (slot {slot}, port {py})"
                    )
                kind = "S"
            else:
                leg_x = px - rs.stub - (0 if is_top or per == 1 else rs.column_pitch)
                kind = kinds[(k, name)]
                if kind == "L":
                    pts = [(leg_x, py), (leg_x, slot)]
                else:
                    lane, col = lanes[(k, name)], columns[(k, name)]
                    pts = [(leg_x, py), (leg_x, lane), (col, lane), (col, slot)]
            routes.append(
                {
                    "index": k,
                    "port": name,
                    "slot_y": slot,
                    "kind": kind,
                    "waypoints": pts,
                    "start": (px, py),
                }
            )
    return routes


def _slot_index(n, k, is_top, per):
    return per * (n - 1 - k) + (0 if is_top or per == 1 else 1)


def _check_legs(route, min_leg):
    chain = [route["start"], *route["waypoints"]]
    for a, b in pairwise(chain[1:]):
        if math.dist(a, b) < min_leg - LEG_EPS:
            raise ValueError(
                f"route {route['port']} of device {route['index']}: a leg of {math.dist(a, b):.1f} um is shorter than two bend radii"
            )


def mirror_devices(devs, die_width):
    """The devices seen from the right facet: x and y reversed, ordered from the right facet outward."""
    return [
        RowDevice(
            die_width - d.x_right,
            die_width - d.x_left,
            -d.y_bottom,
            -d.y_top,
            {k: (die_width - x, -y) for k, (x, y) in d.ports.items()},
        )
        for d in reversed(devs)
    ]


def draw_routes(
    c: gf.Component, planned, port_of, target_of, rs: RouteSettings, transform=lambda p: p
):
    """Draw planned routes with native `route_single`; `transform` maps planned points back to the die frame. Returns route records."""
    records = []
    for r in planned:
        _check_legs(r, 2 * rs.radius)
        src, dst = port_of(r), target_of(r)
        waypoints = [transform(p) for p in r["waypoints"]]
        kwargs = {
            "cross_section": gf.get_cross_section(rs.cross_section, width=float(src.dwidth)),
            "radius": rs.radius,
        }  # the route keeps the width of the port it leaves, bends and straights alike
        if waypoints:
            kwargs["waypoints"] = waypoints
        route = gf.routing.route_single(c, src, dst, on_placer_error="error", **kwargs)
        pts = [tuple(src.dcenter), *waypoints, tuple(dst.dcenter)]
        length = sum(math.dist(a, b) for a, b in pairwise(pts))
        records.append(
            {
                "port": r["port"],
                "index": r["index"],
                "kind": r["kind"],
                "slot_y": r["slot_y"],
                "length_um": round(length, DIGITS),
                "bends": len(waypoints),  # one bend per waypoint of the manhattan route
                "waypoints": waypoints,
                "route": route,
            }
        )
    return records
