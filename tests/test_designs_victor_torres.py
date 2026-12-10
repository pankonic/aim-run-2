"""designs/victor_torres.py: parameter tables (no PDK needed) and a real-PDK build (skipped without the local PDK files)."""

import dataclasses
import importlib.util
import inspect
from pathlib import Path

import pytest

from aim_run2_pdk import activate_pdk
from aim_run2_pdk.config import load_config
from layout import defaults
from layout.settings import BusSettings
from layout.victor_torres import create_victor_torres_device

SCRIPT = Path(__file__).resolve().parent.parent / "designs" / "victor_torres.py"


def load():
    spec = importlib.util.spec_from_file_location("designs_victor_torres", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.parametrize("device", ["design1", "design2"])
def test_every_factory_argument_is_written_out(device):
    mod = load()
    given = set(mod.parameters(device)) | {"placeholders"}  # placeholders: test values, none in a design
    assert given == set(inspect.signature(create_victor_torres_device).parameters)
    assert set(mod.BUS) == {f.name for f in dataclasses.fields(BusSettings)}


def test_tables_carry_the_published_values():
    mod = load()
    assert set(mod.DEVICES) == {"design1", "design2"}
    for table in mod.DEVICES.values():
        assert table["main_ring_width"] == table["aux_ring_width"] == 1.8  # published width
    d1, d2 = mod.DEVICES["design1"], mod.DEVICES["design2"]
    # radii of the 740 nm paper: the two designs are the 100 GHz and the 50 GHz regimes
    assert d2["main_ring_radius"] > 2 * d1["main_ring_radius"] * 0.99
    assert d1["second_bus"] is True and d2["second_bus"] is True
    assert "different regime" in d2["name"]
    assert d1["main_ring_fsr_ghz"] == pytest.approx(99.79)
    assert (d2["main_ring_fsr_ghz"], d2["aux_ring_fsr_ghz"]) == (49.86, 486.5)
    assert defaults.TORRES_DEV1["main_radius"] == d1["main_ring_radius"]  # the default is the paper's value


def test_builds_and_writes_all_four(tmp_path):
    if not load_config().get("AIM_PDK_ROOT"):
        pytest.skip("AIM_PDK_ROOT is not configured")
    try:
        activate_pdk()
    except FileNotFoundError:
        pytest.skip("no local rules file")
    mod = load()
    paths = mod.main(tmp_path)
    assert sorted(p.name for p in paths) == [
        "victor_torres_design1.gds",
        "victor_torres_design2.gds",
    ]
    assert all(p.stat().st_size > 0 for p in paths)
    dual = mod.build("design2")
    assert len([q for q in dual.ports if q.name.startswith("o_")]) == 4
    assert "different regime" in dual.info["name"]
    assert dual.info["lead_crossings"] == 4
    assert all(x["crossing_clear_of_rings"] for x in dual.info["crossings"])
