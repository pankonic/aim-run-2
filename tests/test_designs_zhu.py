"""designs/zhu.py: every factory argument is written out (no PDK needed); builds use the real PDK (skipped without AIM_PDK_ROOT)."""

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


@pytest.mark.parametrize("device", ["design1", "design2"])
def test_every_factory_argument_is_written_out(device):
    mod = load()
    given = set(mod.parameters(device)) | {"placeholders"}  # placeholders: test values, none in a design
    assert given == set(inspect.signature(create_zhu_device).parameters)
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
    dev2, dev3 = (defaults.arguments(load().DEVICES[d], defaults.ZHU_NAMES) for d in ("design1", "design2"))
    assert (dev2["nr_width"], dev2["rc_width"]) == (1.8, 1.5)  # published: Z p3
    assert (dev3["nr_width"], dev3["rc_width"]) == (
        3.4,
        1.8,
    )  # published: Z p4, Methods p8
    assert (dev2["nr_radius"], dev2["rc_radius"]) == (
        225.726,
        247.664,
    )  # simulated: FEM ring solver, 750 nm film
    assert (dev3["nr_radius"], dev3["rc_radius"]) == (
        227.936,
        250.812,
    )  # simulated: FEM ring solver, 750 nm film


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
