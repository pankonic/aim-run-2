"""Zhu device on the fake generic PDK: every number here is a test value, not a design value."""

import dataclasses
import hashlib

import gdsfactory as gf
import klayout.db as kdb
import pytest

from layout.measure import region_distance
from layout.zhu import create_zhu_device
from tests.values import BUS_SET, COUPLER_SET, FAKE_LEVELS, SETTINGS, named_pdk

L = {
    "wg": FAKE_LEVELS["WG"],
    "heater": FAKE_LEVELS["HEATER"],
    "via": FAKE_LEVELS["VIA"],
    "line": FAKE_LEVELS["PAD"],
    "opening": FAKE_LEVELS["PAD_OPEN"],
    "label": FAKE_LEVELS["LABEL"],
}
NR_R, RC_R = 225.726, 247.664  # test value (simulated radii of Dev 2)
W_NR, W_RC = 1.8, 1.5  # test value
GAP = 0.6  # test value
BUS_W = 1.2  # test value
WRAP = 30.0  # test value, degrees
CLEARANCE = 50.0  # test value
COUPLER = COUPLER_SET
TOL = 0.004  # um: a few grid steps of snapping and chord sagitta
ARGS = {
    "rc_bus_ii_clearance": CLEARANCE,
    "bend_radius": 60.0,  # test value
    **SETTINGS,
    "gap_rc_nr": GAP,
    "rc_bus_gap": GAP,
    "rc_bus_width": BUS_W,
    "nr_bus_gap": GAP,
    "nr_bus_width": BUS_W,
    "nr_wrap_angle": WRAP,
    "rc_bus_coupling": "point",
    "rc_wrap_angle": None,
}
COUNTS = (4, 8, 6)  # test value
OPTICAL = ["o_L_i", "o_L_ii", "o_R_i", "o_R_ii"]
ELECTRICAL = ["e_nr_1", "e_nr_2", "e_rc_1", "e_rc_2"]


def build(**kw):
    args = {
        "nr_radius": NR_R,
        "rc_radius": RC_R,
        "nr_width": W_NR,
        "rc_width": W_RC,
        **ARGS,
        **kw,
    }
    return create_zhu_device(**args)


class Read:
    """A built device written to GDS and read back: merged regions per level and the label texts."""

    def __init__(self, comp, path):
        comp.write_gds(path)
        self.ly = kdb.Layout()
        self.ly.read(str(path))
        self.top = self.ly.top_cell()
        self.region = {
            k: kdb.Region(self.top.begin_shapes_rec(self.ly.layer(*v))).merged()
            for k, v in L.items()
        }
        self.top.flatten(True)  # texts and nets are then read in top-cell coordinates
        self.texts = []
        for shape in self.top.shapes(self.ly.layer(*L["label"])).each():
            if shape.is_text():
                pos = shape.text_pos
                self.texts.append((shape.text_string, pos.x * self.ly.dbu, pos.y * self.ly.dbu))
        polys = list(self.region["wg"].each())
        self.rings = sorted((p for p in polys if p.holes() > 0), key=lambda p: p.bbox().center().x)
        self.buses = sorted((p for p in polys if p.holes() == 0), key=lambda p: p.bbox().center().y)


@pytest.fixture(scope="module")
def fake_pdk():
    return named_pdk()


@pytest.fixture(autouse=True)
def _activate_fake_pdk(fake_pdk):
    """Overrides the conftest fixture: the generic level names on fake numbers."""
    fake_pdk.activate()


@pytest.fixture(scope="module")
def dev2(fake_pdk, tmp_path_factory):
    fake_pdk.activate()
    comp = build()
    return comp, Read(comp, tmp_path_factory.mktemp("zhu") / "dev2.gds")


def _separated(a, b, gap):
    """True when the two polygons are at least `gap` apart and closer than gap + TOL (edge-to-edge distance)."""
    dbu = gf.kcl.dbu
    return (
        kdb.Region(a).separation_check(kdb.Region(b), round((gap - TOL) / dbu)).is_empty()
        and not kdb.Region(a).separation_check(kdb.Region(b), round((gap + TOL) / dbu)).is_empty()
    )


def test_ports_orientations_and_unique_names(dev2):
    comp, _ = dev2
    names = [p.name for p in comp.ports]
    assert sorted(names) == sorted(OPTICAL + ELECTRICAL) and len(set(names)) == len(names)
    for name, orient in (("o_L_i", 180), ("o_L_ii", 180), ("o_R_i", 0), ("o_R_ii", 0)):
        assert comp.ports[name].orientation == orient
        assert comp.ports[name].port_type == "optical"
    assert all(comp.ports[n].port_type == "electrical" for n in ELECTRICAL)
    assert {comp.ports[n].orientation for n in ("e_rc_1", "e_rc_2")} == {
        270
    }  # RC leads down, away from bus i
    assert {comp.ports[n].orientation for n in ("e_nr_1", "e_nr_2")} == {
        90
    }  # NR leads up, away from bus ii


def test_facet_ports_sit_at_the_tips(dev2):
    comp, _ = dev2
    p = comp.ports
    assert p["o_L_ii"].dcenter[1] == pytest.approx(0) and p["o_R_ii"].dcenter[1] == pytest.approx(0)
    assert p["o_L_i"].dcenter[1] == p["o_R_i"].dcenter[1]
    assert p["o_L_i"].dcenter[1] > 0  # bus i on top; facet ports are not on a slot grid
    assert p["o_L_i"].dcenter[0] == p["o_L_ii"].dcenter[0] < p["o_R_i"].dcenter[0]
    assert p["o_L_i"].dwidth == pytest.approx(COUPLER.tip_width)
    bb = comp.dbbox()
    assert bb.left == pytest.approx(p["o_L_i"].dcenter[0]) and bb.right == pytest.approx(
        p["o_R_i"].dcenter[0]
    )


def test_rings_are_closed_and_buses_are_single_polygons(dev2):
    _, r = dev2
    assert len(r.rings) == 2 and all(p.holes() == 1 for p in r.rings)
    assert len(r.buses) == 2
    for ring, outer in zip(r.rings, (NR_R + 0.9, RC_R + 0.75), strict=True):
        assert ring.bbox().width() * gf.kcl.dbu == pytest.approx(2 * outer, abs=TOL)


def test_edge_to_edge_gaps_on_the_polygons(dev2):
    _, r = dev2
    nr, rc = r.rings
    bus_ii, bus_i = r.buses
    assert _separated(rc, nr, GAP)
    assert _separated(bus_i, rc, GAP)
    assert _separated(bus_ii, nr, GAP)


def test_uncoupled_bus_stays_clear_of_the_other_ring(dev2):
    _, r = dev2
    nr, rc = r.rings
    bus_ii, bus_i = r.buses
    far = round(7.5 / gf.kcl.dbu)  # test value, slightly under the device headroom
    assert kdb.Region(bus_i).separation_check(kdb.Region(nr), far).is_empty()
    assert kdb.Region(bus_ii).separation_check(kdb.Region(rc), far).is_empty()


def test_heater_metal_never_crosses_a_bus_but_pad_metal_does(dev2):
    comp, r = dev2
    buses = kdb.Region(r.buses[0]) + kdb.Region(r.buses[1])
    assert (r.region["heater"] & buses).is_empty()  # no heater metal over a bus
    crossing = [p for p in r.region["line"].each() if not (kdb.Region(p) & buses).is_empty()]
    assert (
        len(crossing) == comp.info["lead_crossings"] == len(comp.info["crossings"]) == 4
    )  # one per lead
    assert all(x["crossing_clear_of_rings"] for x in comp.info["crossings"])


def test_two_heater_nets_without_a_short(dev2):
    _, r = dev2
    l2n = kdb.LayoutToNetlist(kdb.RecursiveShapeIterator(r.ly, r.top, []))
    layers = {k: l2n.make_layer(r.ly.layer(*L[k]), k) for k in ("heater", "via", "line")}
    l2n.connect(layers["heater"])
    l2n.connect(layers["heater"], layers["via"])
    l2n.connect(layers["via"])
    l2n.connect(layers["via"], layers["line"])
    l2n.connect(layers["line"])
    l2n.extract_netlist()
    nets = list(l2n.netlist().top_circuit().each_net())
    assert len(nets) == 2  # rc and nr: every pad and bridge of a heater is one conductor, no short


def test_pads_and_vias_per_lead_bridge(dev2):
    _, r = dev2
    assert [r.region[k].count() for k in ("opening", "line", "heater")] == list(COUNTS)


def test_labels_beside_each_facet_coupler(tmp_path):
    comp = build(label_prefix="1A")
    r = Read(comp, tmp_path / "l.gds")
    assert sorted(t for t, _, _ in r.texts) == ["1Ai", "1Ai", "1Aii", "1Aii"]
    for text, x, y in r.texts:
        port = comp.ports[f"o_{'L' if x < 0 else 'R'}_{text[2:]}"]
        assert abs(x - port.dcenter[0]) <= 15.0  # test value: within the label offset of the tip
        assert y - port.dcenter[1] == pytest.approx(15.0)  # the default label offset
    assert Read(build(), tmp_path / "n.gds").texts == []


def test_determinism_and_widths_change_the_geometry(tmp_path):
    def digest(comp, name):
        path = tmp_path / f"{name}.gds"
        comp.write_gds(path)
        return hashlib.sha256(path.read_bytes()).hexdigest()

    first = digest(build(), "a")
    assert digest(build(), "b") == first
    assert digest(build(nr_width=3.4, rc_width=1.8), "c") != first  # test value
    assert build(name="free text").info["name"] == "free text"


def test_pulley_rc_coupler_option(tmp_path):
    point = build()
    c = build(rc_bus_coupling="pulley", rc_wrap_angle=WRAP)
    r = Read(c, tmp_path / "p.gds")
    assert c.info["rc_bus_coupling"] == "pulley" and point.info["rc_bus_coupling"] == "point"
    nr, rc = r.rings
    assert _separated(r.buses[1], rc, GAP) and _separated(r.buses[0], nr, GAP)
    assert c.ports["o_L_ii"].dcenter[1] == pytest.approx(0)
    assert r.buses[1].num_points() > Read(point, tmp_path / "q.gds").buses[1].num_points()


def test_no_couplers_ports_are_the_bus_ends(tmp_path):
    c = build(couplers=False, label_prefix="1A")
    assert c.info["couplers"] is False
    assert c.ports["o_L_i"].dwidth == pytest.approx(BUS_W)
    assert c.ports["o_L_i"].dcenter[0] > build().ports["o_L_i"].dcenter[0]
    assert c.info["facet_port_y"]["o_L_ii"] == c.ports["o_L_ii"].dcenter[1]
    assert Read(c, tmp_path / "c.gds").texts == []


def test_rc_to_bus_ii_clearance_is_measured_on_the_polygons(dev2):
    comp, r = dev2
    nr, rc = r.rings
    bus_ii, _ = r.buses
    d = region_distance(kdb.Region(rc), kdb.Region(bus_ii))
    assert d == pytest.approx(CLEARANCE, abs=0.0015)
    assert _separated(rc, nr, GAP)  # the other gaps are unchanged
    import math

    (rcx, rcy), (nrx, nry) = comp.info["centres"]["rc"], comp.info["centres"]["nr"]
    assert comp.info["rc_nr_theta_deg"] == pytest.approx(
        math.degrees(math.atan2(rcy - nry, rcx - nrx)), abs=1e-3
    )
    assert math.hypot(rcx - nrx, rcy - nry) == pytest.approx(
        RC_R + 0.75 + NR_R + 0.9 + GAP, abs=0.003
    )
    assert comp.info["rc_bus_ii_clearance"] == CLEARANCE


def test_orientation_follows_the_paper(dev2):
    """Z Fig. 1c, 2a: RC upper right, NR lower left, bus i (pump) on top, bus ii (drop) at the bottom."""
    comp, _ = dev2
    (rcx, rcy), (nrx, nry) = comp.info["centres"]["rc"], comp.info["centres"]["nr"]
    assert rcx > nrx and rcy > nry
    assert comp.info["facet_port_y"]["o_L_i"] > comp.info["facet_port_y"]["o_L_ii"]
    assert (
        comp.info["port_roles"]["o_L_i"] == "pump in"
        and comp.info["port_roles"]["o_R_ii"] == "drop"
    )
    assert comp.info["port_roles"]["o_R_i"] == "through"
    assert all(x["crossing_clear_of_rings"] for x in comp.info["crossings"])
    assert {(x["ring"], x["bus"]) for x in comp.info["crossings"]} == {("rc", "ii"), ("nr", "i")}


def test_leads_towards_the_own_bus_are_rejected():
    """NR leads towards bus ii run over it: the device raises. RC leads towards bus i cross it far enough from the RC to pass."""
    up = build(heater_lead_direction_rc="up", fan_out=False)
    assert all(x["crossing_clear_of_rings"] for x in up.info["crossings"])
    for fan in (True, False):
        with pytest.raises(ValueError):
            build(heater_lead_direction_nr="down", fan_out=fan)


def test_crossing_count_follows_the_heaters():
    assert build(heater_rc=False).info["lead_crossings"] == 2
    assert build(heater_nr=False).info["lead_crossings"] == 2
    none = build(heater_rc=False, heater_nr=False)
    assert none.info["lead_crossings"] == 0 and not [p for p in none.ports if p.name[0] == "e"]


def test_metadata_records_gaps_placeholders_and_port_map():
    c = build(
        rc_bus_gap=0.3, placeholders=("gap_rc_nr", "rc_bus_gap")
    )  # test value, below the recommended space
    assert c.info["rc_bus_gap"] == 0.3 and c.info["gap_rc_nr"] == GAP
    assert c.info["below_recommended_space"] == ["rc_bus_gap"]
    assert c.info["placeholders"] == ["gap_rc_nr", "rc_bus_gap"]
    assert c.info["port_map"] == {"i": ["o_L_i", "o_R_i"], "ii": ["o_L_ii", "o_R_ii"]}
    assert c.info["rc_centreline_length"] > c.info["nr_centreline_length"] > 0


def test_readback_has_every_level(dev2):
    _, r = dev2
    assert all(not r.region[k].is_empty() for k in ("wg", "heater", "via", "line", "opening"))
    assert r.ly.dbu == pytest.approx(gf.kcl.dbu)


@pytest.mark.parametrize(
    "kw",
    [
        {"nr_radius": -1.0},
        {"rc_radius": float("nan")},
        {"gap_rc_nr": 0.0},
        {"gap_rc_nr": 0.1},  # test value: below the minimum space of the fake rules
        {"rc_bus_gap": 0.1},  # test value
        {"nr_bus_gap": float("inf")},
        {"nr_bus_width": 0.0},
        {"rc_bus_width": 0.05},  # test value: below the minimum width, via the coupler checks
        {"nr_wrap_angle": 0.0},
        {"nr_wrap_angle": 200.0},  # test value
        {"rc_wrap_angle": 20.0},  # test value: only valid with the pulley RC coupler
        {"rc_bus_coupling": "pulley"},  # wrap angle missing
        {"rc_bus_coupling": "tangent"},
        {"nr_width": -2.0},
        {"rc_bus_ii_clearance": 0.0},
        {"rc_bus_ii_clearance": 2000.0},  # test value: dy larger than the centre distance
        {"rc_bus_ii_clearance": 5.0},  # test value: the heater cannot keep its distance to bus ii
        {"bend_radius": -5.0},  # test value
        {"bus": dataclasses.replace(BUS_SET, headroom=-1.0)},  # test value: negative; zero is allowed (only the minimum space applies)
        {"heater_offsets": (1.0,)},  # test value
        {"heater_lead_direction_rc": "left"},
        {"heater_lead_direction_nr": "sideways"},
        {"heater_lead_direction_nr": "down", "fan_out": False},
    ],
)
def test_validation_negatives(kw):
    with pytest.raises(ValueError):
        build(**kw)


def test_heater_arcs_are_kept_apart_by_an_offset(tmp_path, fake_rules):
    c = build()
    assert c.info["heater_offset_um"]["rc"] > 0 and c.info["heater_offset_um"]["nr"] > 0
    assert "unquantified" in c.info["heater_offset_note"]
    assert c.info["heater_gap_um"] >= fake_rules.heater_min_space - 0.002
    r = Read(c, tmp_path / "h.gds")
    arcs = sorted(r.region["heater"].each(), key=lambda p: -p.bbox().area())[:2]
    near = round((fake_rules.heater_min_space - 0.002) / gf.kcl.dbu)
    assert kdb.Region(arcs[0]).separation_check(kdb.Region(arcs[1]), near).is_empty()
    assert build(heater_rc=False).info["heater_offset_um"] == {"nr": 0.0}


def test_wide_gap_needs_no_offset():
    c = build(gap_rc_nr=6.0)  # test value
    assert (
        c.info["heater_offset_um"] == {"rc": 0.0, "nr": 0.0}
        and c.info["heater_offset_note"] == "no offset"
    )


def test_gap_none_resolves_to_the_smallest_allowed_gap(fake_rules):
    low = build(gap_rc_nr=None)
    assert low.info["gap_rc_nr"] == pytest.approx(fake_rules.wg_rec_space, abs=0.002)
    wide = build(gap_rc_nr=GAP)
    assert wide.info["gap_rc_nr"] == pytest.approx(GAP, abs=0.002)
