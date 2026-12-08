"""Unit tests of the shared layout modules: layers, measure, heater offsets, lead fan-out. Fake PDK, test values only."""

import gdsfactory as gf
import klayout.db as kdb
import pytest

from layout import layers
from layout.heaters import heater_distance, heater_offsets, ring_heater
from layout.leads import BusCrossing, heater_with_leads
from layout.measure import check_clear, check_gap, layer_region, rect, region_distance, snap
from tests.values import CROSSING_SET, FAKE_LEVELS, HEATER_SET, named_pdk


@pytest.fixture(autouse=True)
def _activate_fake_pdk():
    named_pdk().activate()


def region_of(c, key):
    return layer_region(c, layers.levels()[key])


def test_levels_resolve_to_the_active_pdk_numbers():
    lv = layers.levels()
    assert lv["wg"] == FAKE_LEVELS["WG"] and lv["line"] == FAKE_LEVELS["PAD"]
    assert lv["opening"] == FAKE_LEVELS["PAD_OPEN"] and lv["label"] == FAKE_LEVELS["LABEL"]
    assert layers.layer_pair(layers.HEATER) == FAKE_LEVELS["HEATER"]


def test_snap_and_region_distance_and_gap_checks():
    assert snap(1.23449) == pytest.approx(1.234) and snap(-0.0004) == 0
    c = gf.Component()
    rect(c, layers.levels()["wg"], 0, 0, 10.0, 1.0)  # test value
    rect(c, layers.levels()["wg"], 0, 3.0, 10.0, 1.0)  # test value: edge gap 2.0
    polys = sorted(layer_region(c, layers.levels()["wg"]).each(), key=lambda p: p.bbox().center().y)
    a, b = kdb.Region(polys[0]), kdb.Region(polys[1])
    assert region_distance(a, b) == pytest.approx(2.0)
    assert check_gap("test", a, b, 2.0005) == pytest.approx(2.0)  # within one grid step
    with pytest.raises(ValueError, match="grid step"):
        check_gap("test", a, b, 2.01)  # test value
    with pytest.raises(ValueError):
        check_clear("test", a, b, 2.5)  # test value
    assert check_clear("test", a, b, 1.5) == pytest.approx(2.0)  # test value


@pytest.mark.parametrize("gap", [0.5, 6.0])  # test value
def test_heater_offsets_keep_the_minimum_space_on_the_polygons(gap, fake_rules):
    ra, rb, wa, wb, hw = 150.0, 120.0, 1.8, 1.8, 2.2  # test value
    oa, ob = heater_offsets((ra, rb), (wa, wb), gap, hw)
    assert ((oa, ob) == (0.0, 0.0)) if gap == 6.0 else (oa > 0 and ob > 0)
    lv = {k: layers.levels()[k] for k in ("heater", "via", "line", "opening")}

    def distance(offsets):
        c = gf.Component()
        for r, w, off, x in (
            (ra, wa, offsets[0], 0.0),
            (rb, wb, offsets[1], ra + wa / 2 + gap + rb + wb / 2),
        ):
            (c << ring_heater(lv, r, w, heater_offset=off, heater_width=hw)).dmove((x, 0))
        return heater_distance(*[region_of_one(c, x) for x in (0, 1)])

    def region_of_one(c, i):
        polys = sorted(region_of(c, "heater").each(), key=lambda p: -p.bbox().area())[:2]
        return kdb.Region(sorted(polys, key=lambda p: p.bbox().center().x)[i])

    assert distance((oa, ob)) >= fake_rules.heater_min_space - 0.005
    if gap == 0.5:
        assert distance((0.0, 0.0)) < fake_rules.heater_min_space  # negative: no offset, tight gap


def test_heater_offsets_impossible_raises():
    with pytest.raises(ValueError):
        heater_offsets(
            (3.0, 2.0), (1.8, 1.8), 0.3, 2.2
        )  # test value: the rings are too small to carry the offset


def crossing_args(coupling_x):
    lv = layers.levels()
    return {
        "layers": {k: lv[k] for k in ("heater", "via", "line", "opening")},
        "radius": 90.0,  # test value
        "ring_width": 1.8,  # test value
        "direction": "up",
        "hs": HEATER_SET,
        "cs": CROSSING_SET,
        "offset": 0.0,
        "centre": (0.0, 0.0),
        "ring": "r",
        "crossing": BusCrossing("i", 160.0, 1.2, coupling_x, 90.0, ()),  # test value
    }


def test_lead_fan_out_moves_the_crossing_away_from_the_coupling_point():
    near = heater_with_leads(**crossing_args(0.0), fan_out=True)[
        1
    ]  # coupling point above the ring centre
    far = heater_with_leads(**crossing_args(500.0), fan_out=True)[
        1
    ]  # test value: coupling point far away
    assert (
        min(abs(x["x"]) for x in near) >= 90.0
    )  # at least the ring radius from the coupling point
    assert min(abs(x["x"]) for x in far) < 90.0  # no fan-out needed: the leads stay at the arc ends
    assert len(near) == len(far) == 2


def test_lead_fan_out_disabled_leaves_the_crossings_at_the_arc_ends():
    _, found = heater_with_leads(**crossing_args(0.0), fan_out=False)
    assert found and all(
        abs(x["x"]) < 90.0 for x in found
    )  # test value: closer than the ring radius


def test_ring_separation_is_measured_on_the_polygons():
    from layout.measure import ring_separation_at
    from tests.values import create_resonator

    ring = layer_region(create_resonator("ring", 90.0, 1.8), "WG")  # test value
    bus_y, bus_w = 90.9 + 3.0 + 0.6, 1.2  # test value: bus edge 3 um above the ring top
    near = ring_separation_at(0.0, bus_y, bus_w, ring, 3.0, 200.0)  # test value
    far = ring_separation_at(74.0, bus_y, bus_w, ring, 3.0, 200.0)  # test value
    assert near == pytest.approx(3.0, abs=0.01)  # test value
    assert far > 3.0 * near  # the ring falls away like x^2 / (2R)
    assert ring_separation_at(500.0, bus_y, bus_w, ring, 3.0, 200.0) == float("inf")  # test value


def test_lead_bridge_keeps_heater_metal_off_the_bus():
    comp, _ = heater_with_leads(**crossing_args(0.0), fan_out=True)
    bus = gf.Component()
    rect(bus, layers.levels()["wg"], 0.0, 160.0, 600.0, 1.2)  # test value
    assert (region_of(comp, "heater") & layer_region(bus, layers.levels()["wg"])).is_empty()
    assert region_of(comp, "line").count() >= 4  # test value: pads plus bridge strips


def test_lead_pads_move_out_when_the_bus_is_far():
    near = heater_with_leads(**crossing_args(0.0), fan_out=True)[0]
    args = crossing_args(0.0)
    args["crossing"] = BusCrossing("i", 300.0, 1.2, 0.0, 90.0, ())  # test value
    far = heater_with_leads(**args, fan_out=True)[0]
    assert far.ports["e1"].dcenter[1] > near.ports["e1"].dcenter[1]


def test_leads_collide_error():
    args = crossing_args(-100.0)  # test value: both leads must move to the same side
    args["hs"] = HEATER_SET
    args["crossing"] = BusCrossing(
        "i", 160.0, 1.2, -100.0, 400.0, ()
    )  # test value: huge keep-out radius
    with pytest.raises(ValueError):
        heater_with_leads(**args, fan_out=True)
