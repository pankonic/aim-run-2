"""Official-deck checks of the primitives on the real PDK. Need the local PDK and desktop KLayout; skipped otherwise.

Layers are addressed by the generic names that the AIM PDK package maps (WG, HEATER, VIA, PAD, PAD_OPEN).
"""

import gdsfactory as gf
import pytest

from aim_run2_pdk import activate_pdk
from aim_run2_pdk.config import load_config
from aim_run2_pdk.drc import FRAME_RELATIVE, category_count, place_with_frame, run_deck
from aim_run2_pdk.layer_map import find_lyp, load_layer_map
from layout.couplers import edge_coupler, pulley_coupler
from layout.heaters import ring_heater
from layout.resonator import create_resonator

CFG = load_config()
PDK = CFG.get("AIM_PDK_ROOT")
KL = CFG.get("KLAYOUT_EXE")
pytestmark = pytest.mark.skipif(not (PDK and KL), reason="needs AIM_PDK_ROOT and KLAYOUT_EXE")
HEATER_LAYERS = {"heater": "HEATER", "via": "VIA", "line": "PAD", "opening": "PAD_OPEN"}


@pytest.fixture
def real():
    """Activate the real PDK (layers from the local .lyp, constants from the local rules file); return the layer map."""
    try:
        activate_pdk()
    except FileNotFoundError:
        pytest.skip("no local rules file")
    return load_layer_map(find_lyp(PDK))


def _check(comp, at, tmp_path, name):
    comp.write_gds(tmp_path / f"{name}.gds")
    frame = f"{PDK}/{FRAME_RELATIVE}"
    full = place_with_frame(tmp_path / f"{name}.gds", frame, tmp_path / f"{name}_full.gds", at)
    markers = run_deck(full, tmp_path / f"{name}.lyrdb", PDK, KL)
    return markers, category_count(tmp_path / f"{name}.lyrdb")


def test_edge_coupler_deck_clean_left_and_right(real, tmp_path):
    left = edge_coupler("WG", side="left")
    m, ncat = _check(left, (0, 4000), tmp_path, "left")
    assert ncat > 50  # the deck really created its rule categories
    assert m == {}
    right = edge_coupler("WG", side="right")
    m, _ = _check(right, (6000, 4000), tmp_path, "right")
    assert m == {}


def test_coupler_negative_control_overlap_outside_band(real, tmp_path):
    """A tip that barely enters the dicing band must raise the overlap marker (proves the rule is exercised)."""
    c = gf.Component("neg_overlap")
    c.add_polygon([(-2, 3999.9), (50, 3999.5), (50, 4000.5), (-2, 4000.1)], layer=real["ZNAM"])
    m, _ = _check(c, (0, 0), tmp_path, "neg")
    assert any(k.startswith("GF726e") for k in m)


@pytest.mark.parametrize("radius", [230.0, 40.0])
def test_ring_heater_deck_clean(real, tmp_path, radius):
    h = ring_heater(HEATER_LAYERS, radius, 1.8)
    m, ncat = _check(h, (3000, 3000), tmp_path, f"heater{int(radius)}")
    assert ncat > 50
    assert m == {}


def test_heater_negative_control_narrow_metal(real, tmp_path):
    c = gf.Component("neg_heater")
    c.add_polygon([(0, 0), (50, 0), (50, 0.5), (0, 0.5)], layer=real["HMAM"])
    m, _ = _check(c, (3000, 3000), tmp_path, "negh")
    assert any(k.startswith("GF832a") for k in m)


@pytest.mark.parametrize(("kind", "length"), [("ring", 0.0), ("racetrack", 120.0)])
def test_resonator_deck_clean(real, tmp_path, kind, length):
    r = create_resonator(kind, 230.0, 1.8, length)
    m, ncat = _check(r, (3000, 4000), tmp_path, kind)
    assert ncat > 50
    assert m == {}


def test_ring_with_pulley_bus_deck_clean(real, tmp_path):
    """Ring plus a pulley bus on the real PDK: recommended-space gap, so the official deck must stay silent."""
    c = gf.Component("ring_pulley")
    c << create_resonator("ring", 230.0, 1.8)
    c << pulley_coupler(230.0, 1.8, 1.4, 0.6, 30.0, 330.0, 150.0)  # test value
    m, ncat = _check(c, (3000, 4000), tmp_path, "pulley")
    assert ncat > 50
    assert m == {}
