import math

import gdsfactory as gf
import klayout.db as kdb
import pytest

from layout.resonator import create_resonator
from pdk.activate import activate_pdk

LAYER = (41, 3)
RADIUS = 87.0
STRAIGHT = 33.5
WIDTH_UM = 1.9
TOL_UM = 0.002  # polygon facets sit within a few nm of the true circle


def _region(comp, tmp_path, name="r", layer=LAYER):
    path = tmp_path / f"{name}.gds"
    comp.write_gds(path)
    ly = kdb.Layout()
    ly.read(str(path))
    return ly, kdb.Region(ly.top_cell().begin_shapes_rec(ly.layer(*layer))).merged()


@pytest.mark.parametrize("kind,length", [("ring", 0.0), ("racetrack", STRAIGHT)])
def test_closed_single_polygon_with_one_hole(fake_rules, tmp_path, kind, length):
    c = create_resonator(fake_rules, kind, RADIUS, WIDTH_UM, length, layer=LAYER)
    _, r = _region(c, tmp_path)
    assert r.count() == 1
    assert next(iter(r.each())).holes() == 1


def test_ring_measured_radii_and_width(fake_rules, tmp_path):
    c = create_resonator(fake_rules, "ring", RADIUS, WIDTH_UM, layer=LAYER)
    ly, r = _region(c, tmp_path)
    dbu = ly.dbu
    poly = next(iter(r.each()))
    outer = poly.bbox().width() * dbu / 2
    hole_box = kdb.Polygon(list(poly.each_point_hole(0))).bbox()
    inner = hole_box.width() * dbu / 2
    assert outer == pytest.approx(RADIUS + WIDTH_UM / 2, abs=TOL_UM)
    assert inner == pytest.approx(RADIUS - WIDTH_UM / 2, abs=TOL_UM)
    assert outer - inner == pytest.approx(WIDTH_UM, abs=2 * TOL_UM)
    assert hole_box.width() == hole_box.height()


def test_racetrack_measured_geometry(fake_rules, tmp_path):
    c = create_resonator(fake_rules, "racetrack", RADIUS, WIDTH_UM, STRAIGHT, layer=LAYER)
    ly, r = _region(c, tmp_path)
    dbu = ly.dbu
    poly = next(iter(r.each()))
    outer = poly.bbox()
    hole = kdb.Polygon(list(poly.each_point_hole(0))).bbox()
    assert outer.width() * dbu == pytest.approx(STRAIGHT + 2 * (RADIUS + WIDTH_UM / 2), abs=TOL_UM)
    assert outer.height() * dbu == pytest.approx(2 * (RADIUS + WIDTH_UM / 2), abs=TOL_UM)
    assert hole.height() * dbu == pytest.approx(2 * (RADIUS - WIDTH_UM / 2), abs=TOL_UM)
    straight_measured = hole.width() * dbu - hole.height() * dbu
    assert straight_measured == pytest.approx(STRAIGHT, abs=2 * TOL_UM)


@pytest.mark.parametrize("kind,length", [("ring", 0.0), ("racetrack", STRAIGHT)])
def test_centreline_length_and_area(fake_rules, tmp_path, kind, length):
    c = create_resonator(fake_rules, kind, RADIUS, WIDTH_UM, length, layer=LAYER)
    expected = 2 * math.pi * RADIUS + 2 * length
    assert c.info["centreline_length"] == pytest.approx(expected)
    ly, r = _region(c, tmp_path)
    area = r.area() * ly.dbu * ly.dbu
    assert area / WIDTH_UM == pytest.approx(
        expected, rel=1e-4
    )  # polygon area equals width times centreline length


def test_metadata_and_anchors(fake_rules):
    c = create_resonator(fake_rules, "racetrack", RADIUS, WIDTH_UM, STRAIGHT, layer=LAYER)
    for key, value in (
        ("kind", "racetrack"),
        ("radius", RADIUS),
        ("width", WIDTH_UM),
        ("straight_length", STRAIGHT),
    ):
        assert c.info[key] == value
    outer = RADIUS + WIDTH_UM / 2
    assert list(c.info["anchor_top_outer"]) == pytest.approx([0.0, outer])
    assert list(c.info["anchor_bottom_outer"]) == pytest.approx([0.0, -outer])
    assert list(c.info["anchor_right_outer"]) == pytest.approx([STRAIGHT / 2 + outer, 0.0])
    assert list(c.info["bend_centre_left"]) == pytest.approx([-STRAIGHT / 2, 0.0])


def test_deterministic(fake_rules, tmp_path):
    a = create_resonator(fake_rules, "racetrack", RADIUS, WIDTH_UM, STRAIGHT, layer=LAYER)
    b = create_resonator(fake_rules, "racetrack", RADIUS, WIDTH_UM, STRAIGHT, layer=LAYER)
    assert a.name == b.name
    _, ra = _region(a, tmp_path, "a")
    _, rb = _region(b, tmp_path, "b")
    assert (ra ^ rb).is_empty()


def test_default_layer_is_active_pdk_waveguide_layer(fake_rules, tmp_path):
    activate_pdk({"WGX": LAYER, "HX": (42, 3)}, wg_layer="WGX", metal_layers={"heater": "HX"})
    try:
        c = create_resonator(fake_rules, "ring", RADIUS, WIDTH_UM)
        _, r = _region(c, tmp_path)
        assert r.count() == 1
    finally:
        gf.gpdk.PDK.activate()


def test_custom_not_implemented(fake_rules):
    with pytest.raises(NotImplementedError):
        create_resonator(fake_rules, "custom", RADIUS, WIDTH_UM, layer=LAYER)


@pytest.mark.parametrize(
    "kw",
    [
        {"kind": "oval"},  # unknown kind
        {"radius": 0},
        {"radius": -RADIUS},
        {"width": 0},
        {"width": -WIDTH_UM},
        {"width": 0.09},  # below the waveguide minimum width of the fake rules
        {"radius": 0.9},  # inner radius would not be positive
        {"kind": "ring", "straight_length": STRAIGHT},  # a ring has no straight
        {"kind": "racetrack", "straight_length": 0},  # racetrack needs a straight
        {"kind": "racetrack", "straight_length": -STRAIGHT},
    ],
)
def test_validation(fake_rules, kw):
    args = {
        "kind": "ring",
        "radius": RADIUS,
        "width": WIDTH_UM,
        "straight_length": 0.0,
        "layer": LAYER,
        **kw,
    }
    with pytest.raises(ValueError):
        create_resonator(fake_rules, **args)
