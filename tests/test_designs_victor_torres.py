"""designs/victor_torres.py: parameter tables (no PDK needed) and a real-PDK build (skipped without the local PDK files)."""

import dataclasses
import importlib.util
import inspect
from pathlib import Path

import pytest

from aim_run2_pdk import activate_pdk
from aim_run2_pdk.config import load_config
from designs.common import split
from layout import defaults
from layout.settings import BusSettings
from layout.victor_torres import create_victor_torres_device

SCRIPT = Path(__file__).resolve().parent.parent / "designs" / "victor_torres.py"


def load():
    spec = importlib.util.spec_from_file_location("designs_victor_torres", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.parametrize("device", ["dev1", "dev1_ref", "dev2", "dev2_ref"])
def test_every_factory_argument_is_written_out(device):
    mod = load()
    assert set(mod.parameters(device)) == set(
        inspect.signature(create_victor_torres_device).parameters
    )
    assert set(mod.BUS) == {f.name for f in dataclasses.fields(BusSettings)}


def test_tables_carry_published_provenance_and_labels():
    mod = load()
    assert set(mod.DEVICES) == {"dev1", "dev1_ref", "dev2", "dev2_ref"}
    for device, table in mod.DEVICES.items():
        assert (
            split(table["main_width"])[0] == split(table["aux_width"])[0] == 1.8
        )  # published width
        assert mod.PUBLISHED[device.split("_")[0]]["source"].startswith("H ")
    # simulated radii reproduce the published FSR regimes (50 GHz vs 100 GHz target), not the published radii
    assert (
        split(mod.DEVICES["dev2"]["main_radius"])[0]
        > 2 * split(mod.DEVICES["dev1"]["main_radius"])[0] * 0.99
    )
    assert (
        split(mod.DEVICES["dev1"]["second_bus"])[0] is True
        and split(mod.DEVICES["dev1_ref"]["second_bus"])[0] is False
    )
    assert "different regime" in split(mod.DEVICES["dev2"]["name"])[0]
    assert split(mod.DEVICES["dev1"]["main_radius"])[1].startswith("simulated")
    assert mod.PUBLISHED["dev1"]["fsr_main_aux_ghz"][0] == pytest.approx(99.79)
    assert mod.PUBLISHED["dev2"]["fsr_main_aux_ghz"] == (49.86, 486.5)
    assert (
        defaults.TORRES_DEV1["main_radius"] == mod.PUBLISHED["dev1"]["main_radius"]
    )  # the default is the paper's value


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
        "victor_torres_dev1.gds",
        "victor_torres_dev1_ref.gds",
        "victor_torres_dev2.gds",
        "victor_torres_dev2_ref.gds",
    ]
    assert all(p.stat().st_size > 0 for p in paths)
    dual = mod.build("dev2")
    assert len([q for q in dual.ports if q.name.startswith("o_")]) == 4
    assert "different regime" in dual.info["name"]
    assert dual.info["lead_crossings"] == 4
    assert all(x["crossing_clear_of_rings"] for x in dual.info["crossings"])
