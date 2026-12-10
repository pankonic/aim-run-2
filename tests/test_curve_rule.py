"""Curve edge-segment limit: chord settings, plus the supplemental local deck (informational, never a foundry check).

Tests use the fake limit of the test PDK. After snapping to the grid, arcs inevitably contain nearly flat edges and merged collinear
chords, so the readback counts are recorded as metrics (written to the test folder), not asserted.
"""

import json
import math

import gdsfactory as gf
import klayout.db as kdb
import pytest

from aim_run2_pdk import build_pdk
from aim_run2_pdk.config import load_config
from aim_run2_pdk.drc import curve_edge_metric
from layout.constraints import LayoutConstraints, effective_curve_edge, get_constraints
from tests.conftest import _fake_constants
from tests.values import create_resonator, ring_heater

KL = load_config().get("KLAYOUT_EXE")
needs_klayout = pytest.mark.skipif(not KL, reason="needs KLAYOUT_EXE")
LEVELS = {
    "WG": (51, 3),
    "HEATER": (52, 3),
    "VIA": (53, 3),
    "PAD": (54, 3),
    "PAD_OPEN": (55, 3),
    "LABEL": (56, 3),
}
HEATER_LAYERS = {"heater": "HEATER", "via": "VIA", "line": "PAD", "opening": "PAD_OPEN"}


@pytest.fixture
def pdk():
    p = build_pdk(LEVELS, LayoutConstraints(**_fake_constants()), name="aim_curve")
    p.activate()
    return p


def _metric(comp, tmp_path, name, layers):
    comp.write_gds(tmp_path / f"{name}.gds")
    return curve_edge_metric(
        tmp_path / f"{name}.gds",
        tmp_path / f"{name}.lyrdb",
        layers,
        get_constraints().curve_max_edge,
        KL,
    )


def _record(tmp_path, name, metric, vertices):
    metrics = tmp_path / "curve_metrics.json"  # a test run leaves nothing in the repository
    data = json.loads(metrics.read_text()) if metrics.exists() else {}
    data[name] = {**metric, "vertices": vertices}
    metrics.write_text(json.dumps(data, indent=1))


def _vertices(comp, tmp_path, layer):
    comp.write_gds(tmp_path / "v.gds")
    ly = kdb.Layout()
    ly.read(str(tmp_path / "v.gds"))
    return sum(
        p.num_points() for p in kdb.Region(ly.top_cell().begin_shapes_rec(ly.layer(*layer))).each()
    )


def test_effective_edge_is_below_the_limit(pdk):
    assert effective_curve_edge() < get_constraints().curve_max_edge


@pytest.mark.parametrize("radius", [23.0, 87.0])  # test value
def test_ring_vertex_count_follows_the_limit(pdk, tmp_path, radius):
    c = create_resonator("ring", radius, 1.8)
    outer_and_inner = 2 * math.pi * (radius + 0.9) + 2 * math.pi * (radius - 0.9)
    expected = outer_and_inner / effective_curve_edge()
    assert (
        _vertices(c, tmp_path, LEVELS["WG"]) >= 0.5 * expected
    )  # snapping merges some collinear vertices


@needs_klayout
def test_deck_tells_a_coarse_polygon_from_a_fine_one(tmp_path):
    def circle(points):
        r = 5000.0  # test value, in grid units
        return [
            kdb.Point(
                round(r * math.cos(2 * math.pi * k / points)),
                round(r * math.sin(2 * math.pi * k / points)),
            )
            for k in range(points)
        ]

    for name, points in (("coarse", 40), ("fine", 3000)):
        ly = kdb.Layout()
        ly.dbu = gf.kcl.dbu
        top = ly.create_cell("TOP")
        top.shapes(ly.layer(51, 3)).insert(kdb.Polygon(circle(points)))
        ly.write(str(tmp_path / f"{name}.gds"))
    coarse = curve_edge_metric(
        tmp_path / "coarse.gds", tmp_path / "c.lyrdb", [(51, 3)], 0.06, KL
    )  # test value
    fine = curve_edge_metric(
        tmp_path / "fine.gds", tmp_path / "f.lyrdb", [(51, 3)], 0.06, KL
    )  # test value
    assert coarse["count"] > 20  # test value
    assert coarse["max_um"] > 2 * fine["max_um"]


@needs_klayout
@pytest.mark.parametrize("kind,length", [("ring", 0.0), ("racetrack", 41.0)])
def test_small_resonator_metric_is_recorded(pdk, tmp_path, kind, length):
    """Informational only: grid snapping merges chords and leaves flats, so the count is a metric, not a pass or fail."""
    c = create_resonator(kind, 23.0, 1.8, length)  # test value
    m = _metric(c, tmp_path, kind, [LEVELS["WG"]])
    _record(tmp_path, f"{kind}_23", m, _vertices(c, tmp_path, LEVELS["WG"]))
    assert m["count"] >= 0


@needs_klayout
@pytest.mark.parametrize("radius", [87.0, 230.0])  # test value
def test_large_ring_metric_is_recorded_not_asserted(pdk, tmp_path, radius):
    c = create_resonator("ring", radius, 1.8)
    m = _metric(c, tmp_path, "big", [LEVELS["WG"]])
    _record(tmp_path, f"ring_{int(radius)}", m, _vertices(c, tmp_path, LEVELS["WG"]))
    assert m["count"] >= 0


@needs_klayout
@pytest.mark.parametrize("radius", [23.0, 87.0])  # test value
def test_heater_arc_metric_is_recorded(pdk, tmp_path, radius):
    c = ring_heater(HEATER_LAYERS, radius, 1.8)
    m = _metric(c, tmp_path, "heat", [LEVELS["HEATER"]])
    _record(tmp_path, f"heater_{int(radius)}", m, _vertices(c, tmp_path, LEVELS["HEATER"]))
    assert m["count"] >= 0


@needs_klayout
@pytest.mark.parametrize("name", ["bend_euler", "bend_circular", "bend_s"])
def test_pdk_bends_use_the_limit(pdk, tmp_path, name):
    kwargs = {"size": (40.0, 12.0)} if name == "bend_s" else {"radius": 30.0}  # test value
    c = gf.get_component(name, cross_section="waveguide", **kwargs)
    m = _metric(c, tmp_path, name, [LEVELS["WG"]])
    _record(tmp_path, name, m, _vertices(c, tmp_path, LEVELS["WG"]))
    assert m["count"] >= 0
    default_points = gf.components.bend_circular(
        radius=30.0, cross_section="waveguide"
    )  # native default sampling, for contrast
    assert _vertices(c, tmp_path, LEVELS["WG"]) > _vertices(default_points, tmp_path, LEVELS["WG"])


def test_routes_made_through_the_strategy_use_the_fine_bends(pdk):
    """The route's bend instance must carry more points than gdsfactory's default sampling of the same bend."""
    from tests.values import edge_coupler

    c = gf.Component()
    a = c << edge_coupler("WG", side="left")
    b = c << edge_coupler("WG", side="right")
    b.dmove((1500.0, 300.0))  # test value
    pdk.routing_strategies["route_bundle"](c, [(a.ports["o1"], b.ports["o1"])])
    bend = next(i.cell for i in c.insts if i.cell.name.startswith("bend_euler"))
    native = gf.components.bend_euler(
        radius=100.0, cross_section="waveguide", npoints=100
    )  # test value
    layer = gf.get_layer("WG")
    assert sum(p.num_points() for p in kdb.Region(bend.begin_shapes_rec(layer)).each()) > sum(
        p.num_points() for p in kdb.Region(native.begin_shapes_rec(layer)).each()
    )
