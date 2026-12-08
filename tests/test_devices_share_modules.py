"""Both device modules are thin composers: they use the shared layout modules and keep no private copies of shared helpers."""

import ast
import inspect
from pathlib import Path

import pytest

from layout.victor_torres import create_victor_torres_device
from layout.zhu import create_zhu_device
from tests.values import named_pdk

LAYOUT = Path(__file__).resolve().parent.parent / "layout"
DEVICES = ("zhu.py", "victor_torres.py")
SHARED = ("assembly", "layers", "leads", "measure", "settings", "resonator", "couplers")


@pytest.fixture(autouse=True)
def _activate_fake_pdk():
    """Overrides the conftest fixture: the generic level names on fake numbers."""
    named_pdk().activate()


def tree(name):
    return ast.parse((LAYOUT / name).read_text(encoding="utf8"))


def defined(name):
    return {n.name for n in ast.walk(tree(name)) if isinstance(n, (ast.FunctionDef, ast.ClassDef))}


@pytest.mark.parametrize("device", DEVICES)
def test_device_imports_the_shared_modules(device):
    imported = {
        n.module.split(".")[1]
        for n in ast.walk(tree(device))
        if isinstance(n, ast.ImportFrom) and n.module and n.module.startswith("layout.")
    }
    assert {"assembly", "measure", "settings", "resonator", "layers"} <= imported


@pytest.mark.parametrize("device", DEVICES)
def test_no_private_helper_is_defined_twice(device):
    mine = {n for n in defined(device) if n.startswith("_")}
    others = set()
    for path in LAYOUT.glob("*.py"):
        if path.name != device:
            others |= {n for n in defined(path.name) if n.startswith("_")}
    assert not mine & others, (
        f"private helpers also defined elsewhere in layout/: {sorted(mine & others)}"
    )
    assert not [
        n
        for n in mine
        if n.startswith(("_rect", "_span", "_pair", "_bridged_heater", "_offset", "_box"))
    ]


def test_shared_helper_names_exist_once():
    for name in ("rect", "box", "snap"):
        assert [
            f for f in LAYOUT.glob("*.py") if f"def {name}(" in f.read_text(encoding="utf8")
        ] == [LAYOUT / "measure.py"]


@pytest.mark.parametrize("factory", [create_zhu_device, create_victor_torres_device])
def test_factories_take_no_layers_and_group_the_settings(factory):
    params = inspect.signature(factory).parameters
    assert "layers" not in params
    assert {
        "bus",
        "heater",
        "coupler",
        "crossing",
        "name",
        "placeholders",
        "label_prefix",
        "couplers",
        "fan_out",
        "heater_offsets",
    } <= set(params)


def test_both_factories_build_their_reference_device_with_no_arguments():
    for factory in (create_zhu_device, create_victor_torres_device):
        comp = factory()
        assert {
            "o_L_i",
            "o_R_i",
            "e_" + ("rc" if factory is create_zhu_device else "main") + "_1",
        } <= {p.name for p in comp.ports}
        for key in (
            "name",
            "placeholders",
            "lead_crossings",
            "crossings",
            "heater_offset_um",
            "heater_gap_um",
            "facet_port_y",
            "topology",
        ):
            assert key in comp.info, key


def test_cache_can_be_cleared_and_two_devices_do_not_share_a_cell():
    import gdsfactory as gf

    a, b = create_zhu_device(), create_victor_torres_device()
    name_a, name_b = a.name, b.name
    assert name_a != name_b
    gf.clear_cache()
    assert create_zhu_device().name == name_a
