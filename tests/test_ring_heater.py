import klayout.db as kdb
import pytest

from tests.values import ring_heater

L = {"heater": (31, 3), "via": (32, 3), "line": (33, 3), "opening": (34, 3)}
SLACK = 1  # rounding tolerance
NEGATIVE = -1
ANG = 45  # same angle limit the foundry deck uses for width/space checks


def _regions(comp, tmp_path):
    path = tmp_path / "h.gds"
    comp.write_gds(path)
    ly = kdb.Layout()
    ly.read(str(path))
    t = ly.top_cell()
    r = {k: kdb.Region(t.begin_shapes_rec(ly.layer(*v))).merged() for k, v in L.items()}
    r["via_raw"] = kdb.Region(t.begin_shapes_rec(ly.layer(*L["via"])))
    return ly, r


@pytest.mark.parametrize("radius", [227.26, 40.0])
def test_structure(fake_rules, tmp_path, radius):
    c = ring_heater(L, radius, 1.8)
    ly, r = _regions(c, tmp_path)
    dbu = ly.dbu
    assert [p.name for p in c.ports] == ["e1", "e2"]
    assert all(p.orientation == 90 and p.port_type == "electrical" for p in c.ports)
    assert r["heater"].count() == 1  # arc, leads and patches form one connected terminal pair path
    assert r["line"].count() == 2 and r["opening"].count() == 2
    # vias: exact squares, each inside heater metal and line pad by at least the enclosure
    n = fake_rules.via_size / dbu
    assert r["via_raw"].count() == 2 * 16
    assert all(
        abs(p.bbox().width() - n) <= SLACK and abs(p.bbox().height() - n) <= SLACK
        for p in r["via_raw"].each()
    )
    assert (r["via_raw"].sized(int(fake_rules.via_in_line / dbu) - SLACK) - r["line"]).is_empty()
    assert (r["via_raw"].sized(int(fake_rules.via_in_metal / dbu) - SLACK) - r["heater"]).is_empty()
    # opening inside the pad by at least the rule enclosure
    enc = int(fake_rules.opening_in_line / dbu) - SLACK
    assert (r["opening"].sized(enc) - r["line"]).is_empty()
    # deck-style width and space checks on every level
    assert (
        r["heater"]
        .width_check(int(fake_rules.heater_min_width / dbu), False, kdb.Region.Euclidian, ANG)
        .is_empty()
    )
    assert (
        r["heater"]
        .space_check(int(fake_rules.heater_min_space / dbu), False, kdb.Region.Euclidian, ANG)
        .is_empty()
    )
    assert r["line"].space_check(int(fake_rules.line_min_space / dbu)).is_empty()
    assert all(p.area() * dbu * dbu >= fake_rules.opening_required_area for p in r["line"].each())


def test_pads_at_pitch_and_above_ring(fake_assumed):
    c = ring_heater(L, 227.26, 1.8)
    e1, e2 = c.ports["e1"], c.ports["e2"]
    assert e2.dcenter[0] - e1.dcenter[0] == pytest.approx(fake_assumed.pad_pitch)
    assert e1.dcenter[1] > 227.26 + 0.9  # pads clear the ring footprint
    assert c.info["heater_squares"] > 0 and "assumed" in c.info


def test_lead_direction_down_is_mirror():
    up = ring_heater(L, 100.0, 1.8, lead_direction="up")
    down = ring_heater(L, 100.0, 1.8, lead_direction="down")
    assert down.ports["e1"].orientation == 270
    assert down.dbbox().top == pytest.approx(-up.dbbox().bottom)
    assert down.dbbox().bottom == pytest.approx(-up.dbbox().top)


@pytest.mark.parametrize("d", ["left", "right", "sideways", ""])
def test_leads_only_up_or_down(d):
    with pytest.raises(ValueError):
        ring_heater(L, 100.0, 1.8, lead_direction=d)


@pytest.mark.parametrize(
    "kw",
    [
        {"radius": 0},
        {"heater_width": 0.5},  # below minimum width
        {"pad_pitch": 80.0},  # pads closer than the line-level spacing
        {"pad_size": 20.0},  # too small for an opening that meets the rules
        {"via_array": (0, 3)},
        {"pad_clearance": NEGATIVE},
    ],
)
def test_validation(kw):
    args = {"radius": 100.0, "ring_width": 1.8, **kw}  # test value
    with pytest.raises(ValueError):
        ring_heater(L, **args)


def test_deterministic_geometry(tmp_path):
    a = ring_heater(L, 150.0, 1.8)
    _, ra = _regions(a, tmp_path)
    b = ring_heater(L, 150.0, 1.8)
    (tmp_path / "b").mkdir()
    _, rb = _regions(b, tmp_path / "b")
    assert (ra["heater"] ^ rb["heater"]).is_empty()


def test_heater_offset_moves_arc_inward_and_default_is_unchanged(fake_rules, tmp_path):
    radius, shift = 60.0, 1.5  # test value
    base = ring_heater(L, radius, 1.8)
    moved = ring_heater(L, radius, 1.8, heater_offset=shift)
    assert (
        ring_heater(L, radius, 1.8, heater_offset=0.0) is base
    )  # same cached cell: hashes unchanged
    _lyb, rb = _regions(base, tmp_path)
    _lym, rm = _regions(moved, tmp_path)  # layouts stay alive for the regions
    n_moved, n_base = rm["via_raw"].count(), rb["via_raw"].count()
    assert rm["heater"].count() == 1 and n_moved == n_base
    # outermost heater extent on the side away from the leads shrinks by the offset
    assert rm["heater"].bbox().bottom - rb["heater"].bbox().bottom == pytest.approx(
        shift / 0.001, abs=3
    )


def test_heater_offset_validation(fake_rules):
    with pytest.raises(ValueError, match="heater_offset"):
        ring_heater(L, 60.0, 1.8, heater_offset=-0.1)
    with pytest.raises(ValueError, match="heater_offset"):
        ring_heater(L, 60.0, 1.8, heater_offset=60.0)
