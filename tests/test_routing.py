"""Row routing on dummy devices (two straight buses each) on the fake PDK: no crossings, planned legs, mirror symmetry, failures with reasons."""

import dataclasses
import functools
import itertools
from itertools import pairwise

import gdsfactory as gf
import pytest

from layout import defaults
from layout.routing import (
    RouteSettings,
    RowDevice,
    gap_needed,
    mirror_devices,
    plan_left,
    window_slots,
)
from layout.rows import RowFamily, build_row, check_row, lane_pitch, routes
from tests.values import named_pdk

BUS = 1.8  # test value
HALF = 150.0  # test value: half width of a dummy device
OFFSET = 250.0  # test value: bus height above and below the centre
FAMILY = RowFamily(top="ii", bottom="i", parts=2)
RS = RouteSettings(
    radius=60.0,
    stub=60.0,
    clearance=20.0,
    lane_pitch=12.0,
    column_pitch=12.0,
    fan_margin=130.0,
    slot_pitch=127.0,
    cross_section="waveguide",
)  # test value


@pytest.fixture(autouse=True)
def _activate_fake_pdk():
    named_pdk().activate()


@functools.cache
def dummy_device() -> gf.Component:
    c = gf.Component("dummy_row_device")
    layer = gf.get_layer("WG")
    for name, y in (("ii", OFFSET), ("i", -OFFSET)):
        c.add_polygon(
            [(-HALF, y - BUS / 2), (HALF, y - BUS / 2), (HALF, y + BUS / 2), (-HALF, y + BUS / 2)],
            layer=layer,
        )
        c.add_port(
            f"o_L_{name}",
            center=(-HALF, y),
            width=BUS,
            orientation=180,
            layer=layer,
            port_type="optical",
        )
        c.add_port(
            f"o_R_{name}",
            center=(HALF, y),
            width=BUS,
            orientation=0,
            layer=layer,
            port_type="optical",
        )
    return c


COUNTER = itertools.count()


def row_of(n: int, gap=None):
    return build_row(
        [dummy_device() for _ in range(n)], FAMILY, RS, gap, name=f"test_row_{n}_{next(COUNTER)}"
    )


@pytest.mark.parametrize("n", [1, 2, 3, 4])
def test_rows_route_without_crossings_or_spacing_violations(n, tmp_path):
    c, records, _ = row_of(n)
    check = check_row(c, n, FAMILY, str(tmp_path / "row.gds"))
    assert (
        check["parts"] == check["expected_parts"] == 2 * n
    )  # a crossing would merge two buses into one part
    assert check["space_violations"] == 0
    assert len(records) == 4 * n


def test_nearest_device_uses_plain_bends_and_the_others_nested_lanes():
    _, records, _ = row_of(3)
    kinds = [r["kind"] for r in records]
    assert (
        kinds.count("S") == 4 and kinds.count("U") == 8
    )  # two ports on each side of the nearest device


def test_slot_window_is_centred_when_it_can_be_and_straight_otherwise():
    n = 4
    centred = window_slots(2 * n, 0.0, 127.0, -OFFSET, 120.0)  # test value
    assert len(set(centred)) == 2 * n
    assert all(a - b == pytest.approx(127.0) for a, b in pairwise(centred))
    assert centred[0] + centred[-1] == pytest.approx(0.0)  # centred
    straight = window_slots(
        2, 0.0, 127.0, -30.0, 120.0
    )  # test value: the centred window starts too close to the port
    assert straight[-1] == -30.0


def test_mirror_reverses_the_order_and_both_axes():
    devs = [RowDevice(0, 10, 5, -5, {"p": (1, 2)}), RowDevice(20, 30, 8, -3, {"p": (21, 4)})]
    m = mirror_devices(devs, 100.0)
    assert m[0].x_left == 70.0 and m[0].y_top == 3 and m[0].ports["p"] == (79, -4)
    assert m[1].x_right == 100.0 and m[1].y_bottom == -5


def test_planned_legs_are_at_least_two_bend_radii():
    n = 3
    devs = []
    for k in range(n):
        x = 1000.0 + k * 500.0
        devs.append(
            RowDevice(
                x - HALF,
                x + HALF,
                200,
                -200,
                {"o_L_ii": (x - HALF, OFFSET), "o_L_i": (x - HALF, -OFFSET)},
            )
        )
    plan = plan_left(
        devs, "o_L_ii", "o_L_i", window_slots(2 * n, 0.0, 127.0, -OFFSET, 2 * RS.radius), 310.0, RS
    )
    from itertools import pairwise

    for r in plan:
        chain = [r["start"], *r["waypoints"]]
        for a, b in pairwise(chain[1:]):
            assert abs(a[0] - b[0]) + abs(a[1] - b[1]) >= 2 * RS.radius - 1e-6


def test_devices_too_close_are_reported_by_the_row_check(tmp_path):
    """Gaps too small for the vertical legs make routes touch: the polygon check reports it (no silent pass)."""
    c, _, _ = row_of(3, gap=gap_needed(RS, 0.0) - 120.0)  # test value
    check = check_row(c, 3, FAMILY, str(tmp_path / "close.gds"))
    assert check["parts"] != check["expected_parts"] or check["space_violations"] > 0


def test_default_settings_exist_for_the_study():
    assert routes().slot_pitch == 127.0  # owner value


def dummy_devices(n=3):
    return [
        RowDevice(
            k * 500.0,
            k * 500.0 + 2 * HALF,
            OFFSET + 30,
            -OFFSET - 30,
            {"o_L_ii": (k * 500.0, OFFSET), "o_L_i": (k * 500.0, -OFFSET)},
        )
        for k in range(n)
    ]


def test_anchored_window_starts_at_the_highest_grid_line_two_radii_below_the_port():
    slots = window_slots(6, 0.0, 127.0, -250.0, 120.0, on_grid=True)  # test value
    lowest = slots[-1]
    assert lowest <= -250.0 - 120.0 + 1e-6 and lowest + 127.0 > -250.0 - 120.0
    assert all(abs(s / 127.0 - round(s / 127.0)) < 1e-9 for s in slots)
    assert all(b - a == pytest.approx(127.0) for a, b in pairwise(reversed(slots)))


def test_a_slot_above_the_lanes_gives_a_two_bend_route():
    devs = dummy_devices(5)
    count = 10  # test value: routes of five devices
    slots = window_slots(count, 0.0, 127.0, -OFFSET, 2 * RS.radius, on_grid=True)
    rs = dataclasses.replace(
        RS, lane_pitch=4.0, column_pitch=4.0
    )  # test value: the tight pitch of the design
    plan = plan_left(devs, "o_L_ii", "o_L_i", slots, 0.0, rs)
    lanes_top = max(d.y_top for d in devs) + rs.clearance + 8 * rs.lane_pitch + 2 * RS.radius
    for r in plan:
        if r["kind"] == "S":
            continue
        if r["slot_y"] >= lanes_top:
            assert r["kind"] == "L" and len(r["waypoints"]) == 2
        else:
            assert len(r["waypoints"]) in (2, 4)
    assert any(r["kind"] == "L" for r in plan)


def test_lane_pitch_follows_the_active_constraints():
    from layout.constraints import get_constraints

    pitch = lane_pitch()
    needed = (defaults.EDGE_COUPLER["bus_width"] + get_constraints().wg_rec_space) * 2**0.5  # the widest bus a lane carries
    slack = 1e-9  # test value
    grid = 0.5  # test value: the route grid
    assert pitch >= needed - slack and pitch - needed < grid + slack
