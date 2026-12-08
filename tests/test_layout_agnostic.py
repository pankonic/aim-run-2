"""layout/ must stay PDK-agnostic (ADR-0008): no pdk imports, no AIM names, factories work on the generic PDK."""

import re
from pathlib import Path

import gdsfactory as gf
import pytest

from layout.constraints import LayoutConstraints, get_constraints
from layout.couplers import edge_coupler
from layout.heaters import ring_heater
from layout.resonator import create_resonator

LAYOUT = Path(__file__).resolve().parent.parent / "layout"
FORBIDDEN = {
    "PDK package import": re.compile(r"^\s*(?:import|from)\s+(?:aim_run2_pdk|pdk)\b", re.MULTILINE),
    "AIM string": re.compile(r"AIM"),
    "AIM level name": re.compile(r"\b(?:ZNAM|SNAM|DIAM|HMAM|HVAM|HLAM|PAAM|TCAM|WGKOAM|METKOAM)\b"),
    "dicing-frame name": re.compile(r"diam", re.IGNORECASE),
    "config of this project": re.compile(r"AIM_|KLAYOUT_EXE"),
}


@pytest.mark.parametrize("path", sorted(LAYOUT.glob("*.py")), ids=lambda p: p.name)
@pytest.mark.parametrize("what", sorted(FORBIDDEN))
def test_layout_files_have_no_pdk_specifics(path, what):
    assert not FORBIDDEN[what].search(path.read_text(encoding="utf-8"))


def test_factories_build_on_generic_pdk_with_generic_constants():
    """The active PDK here is the generic GDSFactory PDK carrying fake constants (conftest)."""
    assert gf.get_active_pdk().name != "aim_thick_sin"
    assert edge_coupler("WG", label="1Ai", label_layer="TEXT").ports["o1"]
    layers = {"heater": "HEATER", "via": "VIA1", "line": "M3", "opening": "M2"}
    assert [p.name for p in ring_heater(layers, 90.0, 1.8).ports] == ["e1", "e2"]
    assert create_resonator("racetrack", 87.0, 1.8, 41.0).info["kind"] == "racetrack"


def test_missing_constants_give_a_clear_error():
    gf.gpdk.PDK.activate()  # plain generic PDK: no constants
    with pytest.raises(TypeError, match="LayoutConstraints"):
        get_constraints()
    with pytest.raises(TypeError):
        create_resonator("ring", 87.0, 1.8)


def test_unset_values_and_unknown_names_are_rejected():
    pdk = gf.gpdk.get_generic_pdk().model_copy(
        update={"constants": LayoutConstraints(wg_min_width=0.3), "name": "partial"}
    )
    pdk.activate()
    with pytest.raises(KeyError, match="unset"):
        get_constraints()
    with pytest.raises(ValueError):
        LayoutConstraints(not_a_constraint=1.0)
