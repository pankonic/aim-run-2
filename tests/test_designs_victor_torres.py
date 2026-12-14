"""dies/victor_torres.py: parameter tables (no PDK needed) and a real-PDK build (skipped without the local PDK files)."""

import dataclasses
import importlib.util
import inspect
from pathlib import Path

import pytest

from aim_run2_pdk import activate_pdk
from aim_run2_pdk.config import load_config
from layout.settings import BusSettings
from layout.victor_torres import create_victor_torres_device

SCRIPT = Path(__file__).resolve().parent.parent / "dies" / "victor_torres.py"


def load():
    spec = importlib.util.spec_from_file_location("designs_victor_torres", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.parametrize("device", ["design1"])
def test_every_factory_argument_is_written_out(device):
    mod = load()
    given = set(mod.parameters(device)) | {
        "placeholders"
    }  # placeholders: test values, none in a design
    assert given == set(inspect.signature(create_victor_torres_device).parameters)
    assert set(mod.BUS) | {"end_width"} == {f.name for f in dataclasses.fields(BusSettings)}  # end_width: the coupler access width


def test_the_design_carries_the_published_fsr_and_the_aux_pulley():
    mod = load()
    assert set(mod.DEVICES) == {"design1"}
    d1 = mod.DEVICES["design1"]
    assert (
        d1["main_ring_width"] == d1["aux_ring_width"] == d1["bus_width"]
    )  # one width for rings and buses
    assert d1["second_bus"] is True
    assert d1["main_ring_fsr_ghz"] == pytest.approx(99.79)  # published
    assert d1["aux_ring_fsr_ghz"] == pytest.approx(967.0)  # published
    assert d1["aux_wrap_angle"] > 0 and d1["aux_bend_radius"] > 0  # bus i wraps the aux ring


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
    ]
    assert all(p.stat().st_size > 0 for p in paths)
    dual = mod.build("design1")
    assert len([q for q in dual.ports if q.name.startswith("o_")]) == 4
    assert dual.info["lead_crossings"] == 4
    assert all(x["crossing_clear_of_rings"] for x in dual.info["crossings"])
