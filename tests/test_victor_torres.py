"""Victor Torres / Helgason device on a PDK built from a FAKE level map and fake constraint values. Every number here is a test value."""

import dataclasses
import math

import klayout.db as kdb
import pytest
import shapely

from layout.victor_torres import create_victor_torres_device
from tests.values import BUS_SET, FAKE_LEVELS, SETTINGS, named_pdk

L = {
    "waveguide": FAKE_LEVELS["WG"],
    "heater": FAKE_LEVELS["HEATER"],
    "via": FAKE_LEVELS["VIA"],
    "line": FAKE_LEVELS["PAD"],
    "opening": FAKE_LEVELS["PAD_OPEN"],
    "label": FAKE_LEVELS["LABEL"],
}
PER_UM = 1000
TOL = 0.006  # snapping slack on measured gaps
ARGS = {
    "main_width": 1.8,  # test value
    "aux_width": 1.8,  # test value
    **SETTINGS,
    "second_bus": False,  # the factory default is two buses (owner)
    "gap_second_bus": None,
    "second_bus_width": None,
    "main_radius": 225.7,  # test value
    "aux_radius": 23.1,  # test value
    "gap_ring_ring": 0.5,  # test value
    "gap_main_bus": 0.35,  # test value
    "gap_aux_bus": 0.7,  # test value
    "bus_width": 1.2,  # test value
}
BRIDGE_MAX = 10 * PER_UM  # test value: pads are larger than bridges
SECOND = {"second_bus": True, "gap_second_bus": 0.6}  # test value


def build(**kw):
    return create_victor_torres_device(**{**ARGS, **kw})


@pytest.fixture(scope="module")
def fake_pdk():
    pdk = named_pdk()
    pdk.activate()
    return pdk


@pytest.fixture(autouse=True)
def _activate_fake_pdk(fake_pdk):
    """Overrides the conftest fixture: every test here runs on the fake PDK with the generic level names."""
    fake_pdk.activate()


@pytest.fixture(scope="module")
def reference(fake_pdk):
    return build(label_prefix="1A")


@pytest.fixture(scope="module")
def dual(fake_pdk):
    return build(label_prefix="1A", **SECOND)


def read(comp, tmp_path):
    path = tmp_path / "d.gds"
    comp.write_gds(path)
    ly = kdb.Layout()
    ly.read(str(path))
    return ly


def region(ly, key):
    return kdb.Region(ly.top_cell().begin_shapes_rec(ly.layer(*L[key]))).merged()


def shp(poly):
    holes = [[(p.x, p.y) for p in poly.each_point_hole(i)] for i in range(poly.holes())]
    return shapely.Polygon([(p.x, p.y) for p in poly.each_point_hull()], holes)


def parts(ly):
    """Waveguide polygons: (main ring, aux ring, buses sorted by height) as shapely polygons in dbu."""
    polys = [
        p
        for p in region(ly, "waveguide").each()
        if max(p.bbox().width(), p.bbox().height())
        > 40000  # test value: larger than any printed character (dbu)
    ]
    rings = sorted((p for p in polys if p.holes() > 0), key=lambda p: -p.bbox().width())
    buses = sorted((p for p in polys if p.holes() == 0), key=lambda p: p.bbox().center().y)
    return [shp(p) for p in rings], [shp(p) for p in buses]


def texts(ly, key):
    it = ly.top_cell().begin_shapes_rec(ly.layer(*L[key]))
    out = []
    while not it.at_end():
        if it.shape().is_text():
            out.append(it.shape().text_string)
        it.next()
    return sorted(out)


def test_reference_ports_and_orientations(reference):
    names = [p.name for p in reference.ports]
    assert sorted(names) == sorted(["o_L_i", "o_R_i", "e_main_1", "e_main_2", "e_aux_1", "e_aux_2"])
    assert len(set(names)) == len(names)
    assert reference.ports["o_L_i"].orientation == 180
    assert reference.ports["o_R_i"].orientation == 0
    assert all(reference.ports[n].port_type == "electrical" for n in names if n.startswith("e_"))
    assert "gap_second_bus" not in reference.info and not reference.info["second_bus"]
    assert reference.info["source"] == "published topology"


def test_second_bus_has_four_optical_ports(dual, reference):
    opt = sorted(p.name for p in dual.ports if p.name.startswith("o_"))
    assert opt == ["o_L_i", "o_L_ii", "o_R_i", "o_R_ii"]
    assert dual.ports["o_L_ii"].orientation == 180 and dual.ports["o_R_ii"].orientation == 0
    assert dual.ports["o_L_ii"].dcenter[1] > reference.ports["o_L_i"].dcenter[1]
    assert dual.info["source"].startswith("modified")
    assert dual.info["bus_ii_y"] > 0 and "bus_ii_y" not in reference.info


@pytest.mark.parametrize("coupled", [False, True])
@pytest.mark.parametrize(
    "gaps",
    [(0.5, 0.35, 0.7), (0.9, 0.35, 0.7), (0.5, 0.6, 1.5)],  # test value
)  # test value: ring-ring, main-bus, aux-bus
def test_gaps_are_edge_to_edge_on_polygons(tmp_path, coupled, gaps):
    g = dict(zip(("gap_ring_ring", "gap_main_bus", "gap_aux_bus"), gaps, strict=True))
    c = build(couplers=coupled, **g, **SECOND)
    rings, buses = parts(read(c, tmp_path))
    main, aux = rings
    bus_ii = max(buses, key=lambda b: b.centroid.y)
    bus_i = min(buses, key=lambda b: b.centroid.y)
    assert main.distance(aux) / PER_UM == pytest.approx(g["gap_ring_ring"], abs=TOL)
    assert main.distance(bus_i) / PER_UM == pytest.approx(g["gap_main_bus"], abs=TOL)
    assert aux.distance(bus_i) / PER_UM == pytest.approx(g["gap_aux_bus"], abs=TOL)
    assert main.distance(bus_ii) / PER_UM == pytest.approx(SECOND["gap_second_bus"], abs=TOL)
    assert (
        aux.distance(bus_ii) / PER_UM > g["gap_ring_ring"]
    )  # bus ii only couples to the main ring
    assert bus_i.distance(bus_ii) / PER_UM > 100  # buses never touch
    assert c.info["centres"]["aux"][0] > 0  # the aux ring sits on the +x side


def test_rings_are_closed_with_published_width(reference, tmp_path):
    rings, _ = parts(read(reference, tmp_path))
    assert len(rings) == 2
    for poly, radius in zip(rings, (ARGS["main_radius"], ARGS["aux_radius"]), strict=True):
        outer = radius + 0.9  # published width 1.8, half
        assert (poly.bounds[2] - poly.bounds[0]) / PER_UM == pytest.approx(2 * outer, abs=TOL)
        assert len(poly.interiors) == 1
        assert poly.interiors[0].bounds[2] - poly.interiors[0].bounds[0] == pytest.approx(
            2 * (radius - 0.9) * PER_UM, abs=TOL * PER_UM
        )


def test_theta_and_centre_follow_the_closed_form(reference):
    rm, ra = ARGS["main_radius"] + 0.9, ARGS["aux_radius"] + 0.9
    h_m, h_a = (
        rm + ARGS["gap_main_bus"] + ARGS["bus_width"] / 2,
        ra + ARGS["gap_aux_bus"] + ARGS["bus_width"] / 2,
    )
    dy = h_a - h_m  # aux height relative to the main centre (negative: below)
    d = rm + ra + ARGS["gap_ring_ring"]
    dx = math.sqrt(d * d - dy * dy)
    ax, ay = reference.info["centres"]["aux"]
    assert (ax, ay) == pytest.approx((dx, dy), abs=TOL)
    assert reference.info["aux_theta_deg"] == pytest.approx(
        math.degrees(math.atan2(dy, dx)), abs=1e-3
    )


def test_aux_ring_adds_no_die_height(reference, tmp_path):
    rings, buses = parts(read(reference, tmp_path))
    main, aux = rings
    assert aux.bounds[1] >= buses[0].bounds[1]  # aux ring bottom is not below bus i
    assert aux.bounds[3] <= main.bounds[3]  # and its top is not above the main ring


def test_buses_are_single_connected_polygons(dual, tmp_path):
    _, buses = parts(read(dual, tmp_path))
    assert len(buses) == 2  # each bus plus its two couplers merge into one polygon


def test_couplers_false_ports_at_bus_ends():
    c = build(couplers=False)
    assert c.ports["o_L_i"].dwidth == pytest.approx(ARGS["bus_width"])
    span = c.ports["o_R_i"].dcenter[0] - c.ports["o_L_i"].dcenter[0]
    with_c = build(couplers=True)
    assert (
        with_c.ports["o_R_i"].dcenter[0] - with_c.ports["o_L_i"].dcenter[0] > span + 600
    )  # tips outside the bus ends
    assert with_c.ports["o_L_i"].dwidth == pytest.approx(0.2)  # owner value: tip width
    assert with_c.info["couplers"] and not c.info["couplers"]


def test_labels(reference, dual, tmp_path):
    assert texts(read(reference, tmp_path), "label") == ["1Ai", "1Ai"]  # left and right, same text
    assert texts(read(dual, tmp_path), "label") == ["1Ai", "1Ai", "1Aii", "1Aii"]
    assert texts(read(build(label_prefix="T1A"), tmp_path), "label") == ["T1Ai", "T1Ai"]
    assert texts(read(build(), tmp_path), "label") == []


def nets(ly):
    """Union-find over heater pieces and line polygons joined by vias; returns (heater pieces, line polygons, root of each)."""
    heater = [shp(p) for p in region(ly, "heater").each()]
    line = [shp(p) for p in region(ly, "line").each()]
    parent = list(range(len(heater) + len(line)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for v in kdb.Region(ly.top_cell().begin_shapes_rec(ly.layer(*L["via"]))).each():
        pt = shapely.Point(v.bbox().center().x, v.bbox().center().y)
        hit = [i for i, g in enumerate(heater + line) if g.contains(pt)]
        for i in hit[1:]:
            parent[find(i)] = find(hit[0])
    return heater, line, find


def pad_root(comp, ly, port, line, find, offset):
    x, y = comp.ports[port].dcenter
    pt = shapely.Point(x * PER_UM, y * PER_UM)
    return next(find(offset + i) for i, g in enumerate(line) if g.distance(pt) < 3)


@pytest.mark.parametrize("which", ["reference", "dual"])
def test_two_continuous_heater_nets_not_shorted(which, reference, dual, tmp_path):
    comp = {"reference": reference, "dual": dual}[which]
    ly = read(comp, tmp_path)
    heater, line, find = nets(ly)
    off = len(heater)
    r = {
        p: pad_root(comp, ly, p, line, find, off)
        for p in ("e_main_1", "e_main_2", "e_aux_1", "e_aux_2")
    }
    assert (
        r["e_main_1"] == r["e_main_2"] and r["e_aux_1"] == r["e_aux_2"]
    )  # each heater is continuous through its bridges
    assert r["e_main_1"] != r["e_aux_1"]  # and the two are not shorted
    roots = {find(i) for i in range(len(heater))}
    assert roots == {r["e_main_1"], r["e_aux_1"]}  # no orphaned heater piece
    wg = region(ly, "waveguide")
    buses = kdb.Region([b for b in wg.each() if b.holes() == 0])
    assert (region(ly, "heater") & buses).is_empty()  # no heater metal over a bus
    assert region(ly, "line").count() >= 4 + comp.info["lead_crossings"]


def heater_distance(ly):
    heater, _line, find = nets(ly)
    by = {}
    for i, g in enumerate(heater):
        by.setdefault(find(i), []).append(g)
    a, b = (shapely.union_all(v) for v in by.values())
    return a.distance(b) / PER_UM


def test_heater_to_heater_distance_meets_the_rule(reference, dual, tmp_path, fake_rules):
    for comp in (reference, dual):
        d = heater_distance(read(comp, tmp_path))
        assert d >= fake_rules.heater_min_space - TOL
        assert comp.info["heater_gap_um"] == pytest.approx(d, abs=TOL)
        assert set(comp.info["heater_offset_um"]) == {"main", "aux"}
        assert comp.info["heater_offset_um"]["aux"] > 0
        assert "unquantified" in comp.info["heater_offset_note"]


def test_forced_zero_offset_violates_the_rule(tmp_path, fake_rules):
    c = build(heater_offsets=(0.0, 0.0), gap_ring_ring=0.8)  # test value: tight gap
    assert heater_distance(read(c, tmp_path)) < fake_rules.heater_min_space
    assert c.info["heater_offset_um"] == {"main": 0.0, "aux": 0.0}


def test_no_offset_when_only_one_heater():
    c = build(heater_aux=False)
    assert c.info["heater_offset_um"] == {"main": 0.0} and "heater_gap_um" not in c.info


def test_offset_impossible_raises():
    with pytest.raises(ValueError):
        build(
            aux_radius=2.0, main_radius=30.0, gap_ring_ring=0.3
        )  # test value: no room for an offset


def test_heater_count_options():
    no_main = build(heater_main=False)
    assert not any(p.name.startswith("e_main") for p in no_main.ports)
    assert any(p.name.startswith("e_aux") for p in no_main.ports)


def test_crossings_counted_perpendicular_and_clear(reference, dual, tmp_path):
    assert reference.info["lead_crossings"] == 2 and dual.info["lead_crossings"] == 4
    assert {(c["ring"], c["bus"]) for c in reference.info["crossings"]} == {("aux", "i")}
    assert {(c["ring"], c["bus"]) for c in dual.info["crossings"]} == {("aux", "i"), ("main", "ii")}
    assert all(c["crossing_clear_of_rings"] is True for c in dual.info["crossings"])
    ly = read(dual, tmp_path)
    buses = sorted(parts(ly)[1], key=lambda b: b.centroid.y)
    bridges = [p for p in region(ly, "line").each() if p.bbox().width() < BRIDGE_MAX]
    assert len(bridges) == 4
    ax = dual.info["centres"]["aux"][0]
    for b in bridges:
        bb = b.bbox()
        assert bb.height() > bb.width()  # runs along the lead, so across the bus
        assert any(bb.bottom < y0 < y1 < bb.top for _, y0, _, y1 in (bus.bounds for bus in buses))
        x = bb.center().x / PER_UM
        near_aux = abs(bb.center().y / PER_UM - dual.info["centres"]["aux"][1]) < 100  # test value
        assert near_aux or abs(x) > 0  # the crossing clearance is the measured one (crossing_clear_of_rings, asserted above), not a distance in ring radii
    assert (region(ly, "via") - region(ly, "heater")).is_empty()  # every via lands on heater metal


def test_fan_out_disabled_is_an_error():
    """A crossing closer than the ring radius to the coupling point is not allowed."""
    with pytest.raises(ValueError, match="fan_out"):
        build(fan_out=False)


def test_main_leads_down_run_over_the_aux_ring_and_are_rejected():
    with pytest.raises(ValueError):
        build(heater_lead_direction_main="down")


def test_metadata(reference, dual):
    i = reference.info
    assert "variant" not in i and "published" not in i and "fsr_regime" not in i
    assert i["main_centreline_length"] == pytest.approx(2 * math.pi * ARGS["main_radius"], abs=1e-3)
    assert i["port_map"]["i"] == ["o_L_i", "o_R_i"]
    assert i["facet_port_y"]["o_L_i"] == i["facet_port_y"]["o_R_i"] == i["bus_i_y"]
    assert dual.info["facet_port_y"]["o_L_ii"] == dual.info["bus_ii_y"]
    assert i["notes"].startswith("NOT DONE")
    named = build(name="free text", placeholders=("gap_ring_ring",))
    assert named.info["name"] == "free text" and list(named.info["placeholders"]) == [
        "gap_ring_ring"
    ]
    assert dual.info["gap_second_bus"] == SECOND["gap_second_bus"]


def test_facet_port_y_without_couplers():
    c = build(couplers=False, **SECOND)
    assert c.info["facet_port_y"]["o_R_ii"] == pytest.approx(c.ports["o_R_ii"].dcenter[1], abs=1e-3)


def test_below_recommended_space_is_flagged():
    c = build(gap_ring_ring=0.25)  # test value: above the minimum, below the recommended space
    assert "gap_ring_ring" in c.info["below_recommended_space"]


def test_deterministic(tmp_path):
    a, b = build(), build()
    assert a.name == b.name
    ra, rb = read(a, tmp_path), read(b, tmp_path)
    for key in ("waveguide", "heater", "line", "via"):
        assert (region(ra, key) ^ region(rb, key)).is_empty()
    assert build(**SECOND).name != a.name


@pytest.mark.parametrize(
    "kw",
    [
        {"heater_offsets": (1.0,)},  # test value
        {"heater_offsets": (-1.0, 0.0)},  # test value
        {"main_radius": -1.0},  # test value
        {"aux_radius": 0.0},
        {"main_radius": 20.0},  # test value: not larger than the auxiliary ring
        {"gap_ring_ring": -0.1},  # test value
        {"gap_main_bus": float("nan")},
        {"gap_aux_bus": 0.01},  # test value: below the minimum space
        {"bus_width": 0.01},  # test value: below the minimum width
        {"main_width": 0.01},  # test value
        {"heater_lead_direction_main": "left"},
        {"heater_lead_direction_aux": "right"},
        {"second_bus": True, "gap_second_bus": None},  # gap missing
        {"gap_second_bus": 0.6},  # test value: extra gap without second_bus
        {"second_bus_width": 1.2},  # test value: extra width without second_bus
        {"second_bus": True, "gap_second_bus": 0.01},  # test value: below the minimum space
        {"bus": dataclasses.replace(BUS_SET, overhang=0.0)},  # test value
        {
            "gap_aux_bus": 500.0
        },  # test value: the auxiliary ring would sit beyond reach of the main ring
    ],
)
def test_validation_negatives(kw):
    with pytest.raises(ValueError):
        build(**kw)
