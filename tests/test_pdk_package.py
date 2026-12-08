"""The pdk/ package, laid out like gdsfactory's gpdk: get_pdk, cross-sections, cells, connectivity, routing strategy.

Most tests build the PDK from a FAKE level map (not foundry numbers); the last ones use the real local PDK when present.
"""

import gdsfactory as gf
import pytest

from aim_run2_pdk import activate_pdk, build_pdk, get_pdk
from aim_run2_pdk.config import load_config
from layout.constraints import LayoutConstraints
from layout.couplers import edge_coupler
from tests.conftest import _fake_constants

FAKE_LEVELS = {  # level names the aliases would map to are not needed: the generic names are given directly
    "WG": (51, 3),
    "HEATER": (52, 3),
    "VIA": (53, 3),
    "PAD": (54, 3),
    "PAD_OPEN": (55, 3),
    "LABEL": (56, 3),
}
CELLS = ("resonator", "edge_coupler", "ring_heater")
XS_NAMES = ("waveguide", "heater", "metal", "pad")


@pytest.fixture
def fake_pdk():
    pdk = build_pdk(FAKE_LEVELS, LayoutConstraints(**_fake_constants()), name="aim_fake")
    pdk.activate()
    return pdk


def test_pdk_fields_follow_the_gpdk_pattern(fake_pdk):
    assert fake_pdk.name == "aim_fake" and fake_pdk.version
    assert set(CELLS) <= set(fake_pdk.cells)
    assert {"straight", "bend_euler", "taper"} <= set(
        fake_pdk.cells
    )  # native components for routing
    assert set(fake_pdk.cross_sections) == set(XS_NAMES)
    assert fake_pdk.connectivity == [("HEATER", "VIA", "PAD")]
    assert "route_bundle" in fake_pdk.routing_strategies
    assert fake_pdk.layer_transitions
    assert isinstance(fake_pdk.constants, LayoutConstraints)


@pytest.mark.parametrize("name", CELLS)
def test_every_registered_cell_builds_by_name(fake_pdk, name):
    c = gf.get_component(name)
    assert c.dbbox().width() > 0


@pytest.mark.parametrize("name", XS_NAMES)
def test_every_cross_section_resolves(fake_pdk, name):
    xs = gf.get_cross_section(name)
    layers = {"waveguide": "WG", "heater": "HEATER", "metal": "PAD", "pad": "PAD"}
    assert tuple(xs.layer) == FAKE_LEVELS[layers[name]]
    assert xs.width > 0


def test_heater_cross_section_width_comes_from_constants(fake_pdk):
    assert gf.get_cross_section("heater").width == pytest.approx(fake_pdk.constants.heater_width)
    assert gf.get_cross_section("pad").width == pytest.approx(fake_pdk.constants.pad_size)


def test_route_bundle_strategy_joins_two_edge_couplers(fake_pdk):
    c = gf.Component()
    a = c << edge_coupler("WG", side="left")
    b = c << edge_coupler("WG", side="right")
    b.dmove((1500.0, 300.0))
    routes = fake_pdk.routing_strategies["route_bundle"](c, [(a.ports["o1"], b.ports["o1"])])
    assert len(routes) == 1
    assert routes[0].length > 0


def test_get_pdk_is_cached_and_activates():
    root = load_config().get("AIM_PDK_ROOT")
    if not root:
        pytest.skip("AIM_PDK_ROOT not set")
    try:
        first = get_pdk()
    except FileNotFoundError:
        pytest.skip("no local rules file")
    assert get_pdk() is first
    assert activate_pdk() is first
    assert gf.get_active_pdk() is first
    assert first.name == "aim_thick_sin"


def test_importing_the_package_never_needs_local_config_and_PDK_fails_clearly(monkeypatch):
    import aim_run2_pdk

    monkeypatch.setattr(aim_run2_pdk, "load_config", dict)
    aim_run2_pdk.get_pdk.cache_clear()
    try:
        with pytest.raises(RuntimeError, match="AIM_PDK_ROOT"):
            _ = aim_run2_pdk.PDK
    finally:
        aim_run2_pdk.get_pdk.cache_clear()
