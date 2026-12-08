"""Official-deck check of a ring with its heater overlaid at the same centre (real PDK; skipped without the local PDK/KLayout)."""

import gdsfactory as gf
import pytest

from aim_run2_pdk.config import load_config
from aim_run2_pdk.drc import FRAME_RELATIVE, category_count, place_with_frame, run_deck
from layout.heaters import ring_heater
from layout.resonator import create_resonator

CFG = load_config()
PDK = CFG.get("AIM_PDK_ROOT")
KL = CFG.get("KLAYOUT_EXE")
pytestmark = pytest.mark.skipif(not (PDK and KL), reason="needs AIM_PDK_ROOT and KLAYOUT_EXE")
HEATER_LAYERS = {"heater": "HEATER", "via": "VIA", "line": "PAD", "opening": "PAD_OPEN"}
RING_WIDTH = 1.8  # owner value
INTERIOR = (3000, 4000)  # test value: well inside the frame, away from every edge
EDGE_BAND_XY = (-2.0, 4000.0)  # test value: starts left of the die edge, inside the dicing band


@pytest.fixture
def active():
    from aim_run2_pdk import activate_pdk

    try:
        activate_pdk()
    except FileNotFoundError:
        pytest.skip("no local rules file")


def _check(comp, at, tmp_path, name):
    comp.write_gds(tmp_path / f"{name}.gds")
    full = place_with_frame(
        tmp_path / f"{name}.gds", f"{PDK}/{FRAME_RELATIVE}", tmp_path / f"{name}_full.gds", at
    )
    markers = run_deck(full, tmp_path / f"{name}.lyrdb", PDK, KL)
    return markers, category_count(tmp_path / f"{name}.lyrdb")


@pytest.mark.parametrize("radius", [230.0, 23.0])
def test_ring_with_heater_overlay_deck_clean(active, tmp_path, radius):
    c = gf.Component(f"overlay_{int(radius)}")
    c << create_resonator("ring", radius, RING_WIDTH)
    c << ring_heater(HEATER_LAYERS, radius, RING_WIDTH)
    m, ncat = _check(c, INTERIOR, tmp_path, f"ov{int(radius)}")
    assert ncat > 50  # the deck really created its rule categories
    assert m == {}


def test_heater_metal_in_dicing_band_raises_marker(active, tmp_path):
    c = gf.Component("neg_overlay")
    x, y = EDGE_BAND_XY
    c.add_polygon([(x, y), (x + 50, y), (x + 50, y + 5), (x, y + 5)], layer=gf.get_layer("HEATER"))
    m, _ = _check(c, (0, 0), tmp_path, "negband")
    assert m
