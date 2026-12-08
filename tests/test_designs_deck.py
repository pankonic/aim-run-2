"""Every project entry of the cell registry builds under the real PDK and passes the official deck on the rules a design controls.

Needs the local PDK and desktop KLayout; skipped otherwise. Facet tips of a device placed mid-die and the recommended-space markers
(GF919cr, placeholder gaps) are expected and only recorded.
"""

import gdsfactory as gf
import pytest

from aim_run2_pdk import activate_pdk
from aim_run2_pdk.config import load_config
from aim_run2_pdk.drc import FRAME_RELATIVE, category_count, place_with_frame, run_deck

CFG = load_config()
PDK = CFG.get("AIM_PDK_ROOT")
KL = CFG.get("KLAYOUT_EXE")
pytestmark = pytest.mark.skipif(not (PDK and KL), reason="needs AIM_PDK_ROOT and KLAYOUT_EXE")
ENTRIES = (
    "zhu_dev2",
    "zhu_dev3",
    "victor_torres_dev1",
    "victor_torres_dev1_ref",
    "victor_torres_dev2",
    "victor_torres_dev2_ref",
)
MUST_BE_ZERO = (
    "GF832c",
    "GF919a",
    "GF919c",
)  # heater space, waveguide space and (non-recommended) curve rules a design controls


@pytest.mark.parametrize("name", ENTRIES)
def test_registry_entry_builds_and_passes_the_deck(name, tmp_path):
    try:
        activate_pdk()
    except FileNotFoundError:
        pytest.skip("no local rules file")
    comp = gf.get_component(name)
    assert comp.info["placeholders"] is not None and comp.info["lead_crossings"] >= 2
    bb = comp.dbbox()
    comp.write_gds(tmp_path / f"{name}.gds")
    frame = f"{PDK}/{FRAME_RELATIVE}"
    at = (3000 - bb.center().x, 4000 - bb.center().y)
    full = place_with_frame(tmp_path / f"{name}.gds", frame, tmp_path / f"{name}_full.gds", at)
    markers = run_deck(full, tmp_path / f"{name}.lyrdb", PDK, KL)
    assert category_count(tmp_path / f"{name}.lyrdb") > 50  # the deck really ran
    print(f"DECK {name}: {dict(sorted(markers.items()))}")
    bad = {
        k: v
        for k, v in markers.items()
        if k.startswith(MUST_BE_ZERO) and not k.startswith("GF919cr")
    }
    assert not bad, bad
