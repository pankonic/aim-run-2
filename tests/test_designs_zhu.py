"""designs/zhu.py: every factory argument is written out (no PDK needed); builds use the real PDK (skipped without AIM_PDK_ROOT)."""

import dataclasses
import importlib.util
import inspect
from pathlib import Path

import pytest

from aim_run2_pdk import activate_pdk
from aim_run2_pdk.config import load_config
from designs.common import split
from layout import defaults
from layout.settings import BusSettings, CouplerSettings, CrossingSettings, HeaterSettings
from layout.zhu import create_zhu_device

SCRIPT = Path(__file__).resolve().parent.parent / "designs" / "zhu.py"


def load():
    spec = importlib.util.spec_from_file_location("designs_zhu", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def zhu_script():
    if not load_config().get("AIM_PDK_ROOT"):
        pytest.skip("AIM_PDK_ROOT not set")
    try:
        activate_pdk()
    except FileNotFoundError:
        pytest.skip("no local rules file")
    return load()


@pytest.mark.parametrize("device", ["dev2", "dev3"])
def test_every_factory_argument_is_written_out(device):
    mod = load()
    assert set(mod.parameters(device)) == set(inspect.signature(create_zhu_device).parameters)
    for table, cls in ((mod.BUS, BusSettings),):
        assert set(table) == {f.name for f in dataclasses.fields(cls)}


def test_shared_settings_tables_cover_every_field():
    from designs.common import COUPLER, CROSSING, HEATER

    for table, cls in (
        (HEATER, HeaterSettings),
        (COUPLER, CouplerSettings),
        (CROSSING, CrossingSettings),
    ):
        assert set(table) == {f.name for f in dataclasses.fields(cls)}


def test_published_widths_and_simulated_radii():
    dev2, dev3 = load().DEVICES["dev2"], load().DEVICES["dev3"]
    assert (split(dev2["nr_width"])[0], split(dev2["rc_width"])[0]) == (1.8, 1.5)  # published: Z p3
    assert (split(dev3["nr_width"])[0], split(dev3["rc_width"])[0]) == (
        3.4,
        1.8,
    )  # published: Z p4, Methods p8
    assert split(dev2["nr_width"])[1].startswith("published") and split(dev3["nr_radius"])[
        1
    ].startswith("simulated")
    assert (split(dev2["nr_radius"])[0], split(dev2["rc_radius"])[0]) == (
        225.726,
        247.664,
    )  # simulated: FEM ring solver, 750 nm film
    assert (split(dev3["nr_radius"])[0], split(dev3["rc_radius"])[0]) == (
        227.936,
        250.812,
    )  # simulated: FEM ring solver, 750 nm film


def test_dev2_equals_the_factory_defaults_except_where_noted():
    mod = load()
    for key, value in defaults.ZHU_DEV2.items():
        assert mod.DEVICES["dev2"][key][0] == value


@pytest.mark.parametrize("device", ["dev2", "dev3"])
def test_builders_make_the_device(zhu_script, device):
    comp = zhu_script.build(device)
    table = zhu_script.DEVICES[device]
    assert comp.info["name"] == split(table["name"])[0]
    assert (comp.info["nr_width"], comp.info["rc_width"]) == (
        split(table["nr_width"])[0],
        split(table["rc_width"])[0],
    )
    assert (comp.info["nr_radius"], comp.info["rc_radius"]) == (
        split(table["nr_radius"])[0],
        split(table["rc_radius"])[0],
    )
    assert comp.info["rc_bus_coupling"] == "pulley"
    assert comp.info["lead_crossings"] == 4
    assert {"o_L_i", "o_R_i", "o_L_ii", "o_R_ii", "e_rc_1", "e_nr_2"} <= {
        p.name for p in comp.ports
    }
    assert not comp.info["placeholders"]  # every coupling value comes from the simulation tables


def test_main_writes_both_gds(zhu_script, tmp_path):
    paths = zhu_script.main(tmp_path / "designs")
    assert [p.name for p in paths] == ["zhu_dev2.gds", "zhu_dev3.gds"]
    assert all(p.stat().st_size > 0 for p in paths)
