import math

import klayout.db as kdb
import pytest

from layout.constraints import effective_curve_edge
from layout.couplers import pulley_coupler
from tests.values import create_resonator

WGL = (51, 3)  # fake level, not a foundry number
PER_UM = 1000  # nanometres per micrometre
RING = 87.0  # test value, centreline radius
RING_WIDTH = 1.8
BUS_WIDTH = 1.2  # test value
GAP = 0.45  # test value
WRAP = 40.0  # test value, degrees
TAIL = {"wg_length": 160.0, "bend_radius": 60.0}  # test value


def _build(**kw):
    args = {
        "radius": RING,
        "ring_width": RING_WIDTH,
        "bus_width": BUS_WIDTH,
        "gap": GAP,
        "coupling_angle": WRAP,
        **TAIL,
        **kw,
    }
    return pulley_coupler(**args)


def _polygons(comp, tmp_path, name="p"):
    path = tmp_path / f"{name}.gds"
    comp.write_gds(path)
    ly = kdb.Layout()
    ly.read(str(path))
    layer = ly.layer(*WGL)
    return ly, kdb.Region(ly.top_cell().begin_shapes_rec(layer))


def test_ports_and_no_ring_inside(tmp_path):
    c = _build(layer=WGL)
    assert sorted(p.name for p in c.ports) == ["o1", "o2"]
    assert c.ports["o1"].orientation == 180 and c.ports["o2"].orientation == 0
    assert c.ports["o1"].dwidth == pytest.approx(BUS_WIDTH)
    _, region = _polygons(c, tmp_path)
    # nothing sits on the ring: the bus polygons stay outside the ring's inner radius
    inner = RING - RING_WIDTH / 2
    for poly in region.each():
        assert all(math.hypot(p.x, p.y) / PER_UM > inner for p in poly.each_point_hull())


@pytest.mark.parametrize("gap", [0.45, 0.8])  # test value
@pytest.mark.parametrize("ring", [87.0, 200.0])  # test value
def test_edge_to_edge_gap_is_measured_on_the_polygons(tmp_path, gap, ring):
    c = _build(layer=WGL, gap=gap, radius=ring, wg_length=ring + 80.0)
    keep, region = _polygons(c, tmp_path)
    assert keep is not None
    outer = ring + RING_WIDTH / 2
    nearest = min(
        math.hypot(p.x, p.y) / PER_UM - outer
        for poly in region.each()
        for p in poly.each_point_hull()
    )
    assert nearest == pytest.approx(gap, abs=0.002)  # within about two grid steps of snapping


def test_clearance_check_rejects_a_bus_that_runs_into_the_ring(monkeypatch):
    """The construction never intrudes for valid inputs, so the check is exercised with a deliberately broken cell."""
    import gdsfactory as gf

    from layout import couplers

    def broken(*args, **kwargs):
        c = gf.Component()
        c.add_polygon([(0, 0), (20, 0), (20, 2), (0, 2)], layer=WGL)  # sits inside the ring
        return c

    monkeypatch.setattr(couplers, "_pulley_cell", broken)
    with pytest.raises(ValueError, match="clearance"):
        _build(
            layer=WGL, gap=0.77
        )  # a gap no other test uses: gdsfactory caches the public cell by its arguments  # test value


def test_wrap_angle_sets_the_arc_extent(tmp_path):
    keep_n, narrow = _polygons(_build(layer=WGL, coupling_angle=20.0), tmp_path, "n")  # test value
    keep_w, wide = _polygons(_build(layer=WGL, coupling_angle=90.0), tmp_path, "w")  # test value
    assert keep_n is not keep_w  # the layouts must stay alive while their regions are read
    outer = RING + RING_WIDTH / 2 + GAP + 0.01

    def arc_points(region):
        return sum(
            1
            for poly in region.each()
            for p in poly.each_point_hull()
            if math.hypot(p.x, p.y) / PER_UM < outer + BUS_WIDTH
        )

    assert arc_points(wide) > arc_points(narrow)


def test_point_count_follows_the_curve_limit(tmp_path):
    c = _build(layer=WGL)
    _, region = _polygons(c, tmp_path)
    wrap_radius = RING + RING_WIDTH / 2 + GAP + BUS_WIDTH / 2
    expected = (
        2 * math.radians(WRAP) * wrap_radius / effective_curve_edge()
    )  # two edges of the bus along the wrap
    assert sum(p.num_points() for p in region.each()) >= 0.4 * expected


def test_together_with_the_ring_the_gap_holds(tmp_path):
    ring = create_resonator("ring", RING, RING_WIDTH, layer=WGL)
    bus = _build(layer=WGL)
    from gdsfactory import Component

    top = Component()
    top << ring
    top << bus
    _, region = _polygons(top, tmp_path)
    assert region.merged().count() == 2  # ring and bus stay separate polygons


@pytest.mark.parametrize(
    "kw",
    [
        {"wg_length": 30.0},  # test value: too short for the wrap and the bends
        {"gap": 0.01},  # below the waveguide minimum space of the fake rules
        {"bus_width": 0.09},
        {"coupling_angle": 0.0},
        {"coupling_angle": 200.0},  # test value
        {"radius": -1.0},
        {"bend_radius": 0.0},
    ],
)
def test_validation(kw):
    with pytest.raises(ValueError):
        _build(layer=WGL, **kw)


def test_a_narrow_wrap_widens_to_the_access_width_over_the_taper_length(tmp_path):
    access, taper = 1.5, 40.0  # test value
    c = _build(layer=WGL, access_width=access, taper_length=taper)
    assert c.ports["o1"].width == pytest.approx(access) and c.ports["o2"].width == pytest.approx(access)
    assert c.info["access_width"] == access and c.info["taper_length"] == taper
    _, region = _polygons(c, tmp_path, "tapered")
    poly = next(iter(region.merged().each()))
    assert poly.holes() == 0
    xs = sorted({round(pt.x / PER_UM, 1) for pt in poly.each_point_hull()})
    left = -TAIL["wg_length"]
    ys_at = lambda x: [pt.y / PER_UM for pt in poly.each_point_hull() if abs(pt.x / PER_UM - x) < 0.05]
    width_at = lambda x: max(ys_at(x)) - min(ys_at(x))
    assert width_at(left) == pytest.approx(access, abs=0.01)
    assert width_at(left + taper) == pytest.approx(BUS_WIDTH, abs=0.01)  # tapered over exactly the taper length
    assert xs[0] == pytest.approx(left, abs=0.1)


def test_the_taper_needs_room_in_the_tail():
    with pytest.raises(ValueError, match="taper"):
        _build(layer=WGL, access_width=1.5, taper_length=500.0)  # test value
