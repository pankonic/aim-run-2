"""dies/zhu.py: every factory argument is written out (no PDK needed); builds use the real PDK (skipped without AIM_PDK_ROOT)."""

import dataclasses
import importlib.util
import inspect
from pathlib import Path

import pytest

from aim_run2_pdk import activate_pdk
from aim_run2_pdk.config import load_config
from layout import defaults
from layout.settings import BusSettings, CouplerSettings, CrossingSettings, HeaterSettings
from layout.zhu import create_zhu_device

SCRIPT = Path(__file__).resolve().parent.parent / "dies" / "zhu.py"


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


@pytest.mark.parametrize("device", ["design1", "design2"])
def test_every_factory_argument_is_written_out(device):
    mod = load()
    given = set(mod.parameters(device)) | {
        "placeholders",  # test values, none in a design
        "pulley_taper_length",  # the shared taper default
    }
    assert given == set(inspect.signature(create_zhu_device).parameters)
    for table, cls in ((mod.BUS, BusSettings),):
        assert set(table) | {"end_width"} == {
            f.name for f in dataclasses.fields(cls)
        }  # end_width: the coupler access width


def test_shared_settings_tables_cover_every_field():
    from dies.common import COUPLER, CROSSING, HEATER

    for table, cls in (
        (HEATER, HeaterSettings),
        (COUPLER, CouplerSettings),
        (CROSSING, CrossingSettings),
    ):
        assert set(table) == {f.name for f in dataclasses.fields(cls)}


def test_widths_and_radii_of_the_two_designs():
    d1, d2 = (
        defaults.arguments(load().DEVICES[d], defaults.ZHU_NAMES) for d in ("design1", "design2")
    )
    assert (d1["nr_width"], d1["rc_width"]) == (1.4, 1.4)  # owner
    assert (d2["nr_width"], d2["rc_width"]) == (3.4, 1.8)  # published: Z p4, Methods p8
    assert (d1["nr_radius"], d1["rc_radius"]) == (
        231.405,
        255.099,
    )  # simulated: FSR 96.9 / 87.9 GHz
    assert (d2["nr_radius"], d2["rc_radius"]) == (
        230.229,
        253.345,
    )  # simulated: NR 99.0 GHz, RC 89.1 GHz
    assert (
        d1["nr_pulley_width"] < d1["nr_bus_width"] and d1["rc_pulley_width"] < d1["rc_bus_width"]
    )  # design 1: narrower in the wrap
    assert (
        d2["nr_pulley_width"] != d2["nr_bus_width"] and d2["rc_pulley_width"] != d2["rc_bus_width"]
    )  # design 2: phase-matched width


def test_design1_equals_the_factory_defaults_except_where_noted():
    mod = load()
    for key, value in defaults.ZHU_DEV2.items():
        assert defaults.arguments(mod.DEVICES["design1"], defaults.ZHU_NAMES)[key] == value


@pytest.mark.parametrize("device", ["design1", "design2"])
def test_builders_make_the_device(zhu_script, device):
    comp = zhu_script.build(device)
    table = defaults.arguments(zhu_script.DEVICES[device], defaults.ZHU_NAMES)
    assert comp.info["name"] == table["name"]
    assert (comp.info["nr_width"], comp.info["rc_width"]) == (
        table["nr_width"],
        table["rc_width"],
    )
    assert (comp.info["nr_radius"], comp.info["rc_radius"]) == (
        table["nr_radius"],
        table["rc_radius"],
    )
    assert comp.info["rc_bus_coupling"] == "pulley"
    assert comp.info["lead_crossings"] == 4
    assert {"o_L_i", "o_R_i", "o_L_ii", "o_R_ii", "e_rc_1", "e_nr_2"} <= {
        p.name for p in comp.ports
    }
    assert not comp.info["placeholders"]  # every coupling value comes from the simulation tables


def test_main_writes_both_gds(zhu_script, tmp_path):
    paths = zhu_script.main(tmp_path / "designs")
    assert [p.name for p in paths] == ["zhu_design1.gds", "zhu_design2.gds"]
    assert all(p.stat().st_size > 0 for p in paths)
