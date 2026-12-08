"""Official-deck checks of the primitives. Need the local PDK and desktop KLayout; skipped otherwise."""

import gdsfactory as gf
import pytest

from layout.config import load_config
from layout.couplers import edge_coupler
from layout.heaters import ring_heater
from layout.resonator import create_resonator
from pdk.drc import FRAME_RELATIVE, category_count, place_with_frame, run_deck
from pdk.layers import find_lyp, load_layer_map
from pdk.rules import load_rules

CFG = load_config()
PDK = CFG.get("AIM_PDK_ROOT")
KL = CFG.get("KLAYOUT_EXE")
pytestmark = pytest.mark.skipif(not (PDK and KL), reason="needs AIM_PDK_ROOT and KLAYOUT_EXE")


@pytest.fixture(scope="module")
def real():
    try:
        rules, assumed = load_rules()
    except FileNotFoundError:
        pytest.skip("no local rules file")
    return rules, assumed, load_layer_map(find_lyp(PDK))


def _check(comp, at, tmp_path, name):
    comp.write_gds(tmp_path / f"{name}.gds")
    full = place_with_frame(
        tmp_path / f"{name}.gds", f"{PDK}/{FRAME_RELATIVE}", tmp_path / f"{name}_full.gds", at
    )
    markers = run_deck(full, tmp_path / f"{name}.lyrdb", PDK, KL)
    return markers, category_count(tmp_path / f"{name}.lyrdb")


def test_edge_coupler_deck_clean_left_and_right(real, tmp_path):
    rules, assumed, lm = real
    gf.gpdk.PDK.activate()
    wg = lm["ZNAM"]
    left = edge_coupler(rules, wg, side="left", facet_overlap=assumed.facet_overlap)
    m, ncat = _check(left, (0, 4000), tmp_path, "left")
    assert ncat > 50  # the deck really created its rule categories
    assert m == {}
    right = edge_coupler(rules, wg, side="right", facet_overlap=assumed.facet_overlap)
    m, _ = _check(right, (6000, 4000), tmp_path, "right")
    assert m == {}


def test_coupler_negative_control_overlap_outside_band(real, tmp_path):
    """A tip that barely enters the dicing band must raise the overlap marker (proves the rule is exercised)."""
    _, _, lm = real
    gf.gpdk.PDK.activate()
    c = gf.Component("neg_overlap")
    c.add_polygon([(-2, 3999.9), (50, 3999.5), (50, 4000.5), (-2, 4000.1)], layer=lm["ZNAM"])
    m, _ = _check(c, (0, 0), tmp_path, "neg")
    assert any(k.startswith("GF726e") for k in m)


@pytest.mark.parametrize("radius", [230.0, 40.0])
def test_ring_heater_deck_clean(real, tmp_path, radius):
    rules, assumed, lm = real
    gf.gpdk.PDK.activate()
    layers = {"heater": lm["HMAM"], "via": lm["HVAM"], "line": lm["HLAM"], "opening": lm["PAAM"]}
    h = ring_heater(rules, assumed, layers, radius, 1.8)
    m, ncat = _check(h, (3000, 3000), tmp_path, f"heater{int(radius)}")
    assert ncat > 50
    assert m == {}


def test_heater_negative_control_narrow_metal(real, tmp_path):
    _, _, lm = real
    gf.gpdk.PDK.activate()
    c = gf.Component("neg_heater")
    c.add_polygon([(0, 0), (50, 0), (50, 0.5), (0, 0.5)], layer=lm["HMAM"])
    m, _ = _check(c, (3000, 3000), tmp_path, "negh")
    assert any(k.startswith("GF832a") for k in m)


@pytest.mark.parametrize(("kind", "length"), [("ring", 0.0), ("racetrack", 120.0)])
def test_resonator_deck_clean(real, tmp_path, kind, length):
    rules, _, lm = real
    gf.gpdk.PDK.activate()
    r = create_resonator(rules, kind, 230.0, 1.8, length, layer=lm["ZNAM"])
    m, ncat = _check(r, (3000, 4000), tmp_path, kind)
    assert ncat > 50
    assert m == {}
