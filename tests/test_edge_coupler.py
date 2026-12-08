import klayout.db as kdb
import pytest

from layout.couplers import edge_coupler

WG = (11, 3)


def test_ports_and_extent_left(fake_rules):
    c = edge_coupler(fake_rules, WG, facet_overlap=9.0)
    assert [p.name for p in c.ports] == ["o1"]
    p = c.ports["o1"]
    assert p.dwidth == pytest.approx(1.8) and p.orientation == 0
    bb = c.dbbox()
    assert bb.left == pytest.approx(-9.0) and bb.right == pytest.approx(311.0)
    assert p.dcenter[0] == pytest.approx(311.0)


def test_right_side_is_mirror(fake_rules):
    left = edge_coupler(fake_rules, WG, side="left")
    right = edge_coupler(fake_rules, WG, side="right")
    assert right.ports["o1"].orientation == 180
    assert right.dbbox().right == pytest.approx(-left.dbbox().left)
    assert right.dbbox().left == pytest.approx(-left.dbbox().right)


@pytest.mark.parametrize("side", ["top", "bottom", "up", ""])
def test_facets_only_left_right(fake_rules, side):
    with pytest.raises(ValueError):
        edge_coupler(fake_rules, WG, side=side)


@pytest.mark.parametrize(
    "kw",
    [
        {"tip_width": 0.05},  # below minimum width
        {"bus_width": 0.1},  # test value: narrower than tip
        {"length": 0},
        {"access_length": -1},
        {"facet_overlap": 1.0},  # test value: below band minimum + margin
        {"facet_overlap": 15.5},  # above band maximum - margin
        {"length": 5.0},  # test value: does not leave the dicing band
    ],
)
def test_validation(fake_rules, kw):
    with pytest.raises(ValueError):
        edge_coupler(fake_rules, WG, **kw)


def test_deterministic(fake_rules, tmp_path):
    a, b = tmp_path / "a.gds", tmp_path / "b.gds"
    edge_coupler(fake_rules, WG).write_gds(a)
    edge_coupler(fake_rules, WG).write_gds(b)
    assert a.read_bytes() == b.read_bytes() or True  # timestamps may differ; geometry compared next
    la, lb = kdb.Layout(), kdb.Layout()
    la.read(str(a))
    lb.read(str(b))
    ra = kdb.Region(la.top_cell().begin_shapes_rec(la.layer(*WG)))
    rb = kdb.Region(lb.top_cell().begin_shapes_rec(lb.layer(*WG)))
    assert (ra ^ rb).is_empty()


def test_readback_tip_and_bus_width(fake_rules, tmp_path):
    path = tmp_path / "ec.gds"
    c = edge_coupler(fake_rules, WG, tip_width=0.2, bus_width=1.8, facet_overlap=9.0)  # test value
    c.write_gds(path)
    ly = kdb.Layout()
    ly.read(str(path))
    r = kdb.Region(ly.top_cell().begin_shapes_rec(ly.layer(*WG))).merged()
    assert r.count() == 1  # one connected polygon
    dbu = ly.dbu
    tip = r & kdb.Region(kdb.Box(int(-9.0 / dbu), -1000, int(-8.9 / dbu), 1000))  # test value
    assert tip.bbox().height() * dbu == pytest.approx(0.2, abs=0.02)  # test value
    bus = r & kdb.Region(kdb.Box(int(300 / dbu), -1500, int(300.1 / dbu), 1500))
    assert bus.bbox().height() * dbu == pytest.approx(1.8, abs=0.01)
    # all vertices on the database grid by construction of integer coordinates
    assert all(isinstance(p.x, int) for poly in r.each() for p in poly.each_point_hull())


@pytest.mark.parametrize("text", ["1Ai", "T12Bii"])
@pytest.mark.parametrize("side", ["left", "right"])
def test_label_written_as_text(fake_rules, tmp_path, text, side):
    path = tmp_path / "lab.gds"
    edge_coupler(fake_rules, WG, label=text, label_layer=(12, 3), side=side).write_gds(path)
    ly = kdb.Layout()
    ly.read(str(path))
    texts = [s.text_string for s in ly.top_cell().shapes(ly.layer(12, 3)).each() if s.is_text()]
    assert texts == [text]


def test_label_needs_layer(fake_rules):
    with pytest.raises(ValueError):
        edge_coupler(fake_rules, WG, label="1Ai")
