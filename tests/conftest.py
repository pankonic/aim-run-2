"""Shared fixtures. Every number here is FAKE test data, deliberately not a foundry value."""

from dataclasses import asdict

import gdsfactory as gf
import pytest

from layout.constraints import Assumptions, Constraints, LayoutConstraints

FAKE_LAYERS = {
    "WG": (11, 3),
    "DICE": (12, 3),
    "HM": (13, 3),
    "HV": (14, 3),
    "HL": (15, 3),
    "OP": (16, 3),
}


def _fake_constants() -> dict:
    return {**asdict(_make_constraints()), **asdict(_make_assumptions())}


@pytest.fixture(scope="session")
def _generic_pdk():
    """Generic GDSFactory PDK carrying the fake constraint and assumption values in its constants."""
    pdk = gf.gpdk.get_generic_pdk().model_copy(
        update={"constants": LayoutConstraints(**_fake_constants()), "name": "generic_fake"}
    )
    pdk.activate()
    return pdk


def _make_constraints() -> Constraints:
    return Constraints(
        wg_min_width=0.12,  # test value: below the default coupler tip width
        wg_min_space=0.23,
        wg_rec_space=0.43,
        heater_min_width=1.1,
        heater_min_space=4.7,
        heater_min_area=5.3,
        via_size=0.37,
        via_space=0.43,
        via_in_line=0.07,
        via_in_metal=0.09,
        line_min_width=1.7,
        line_min_space=1.3,
        line_min_area=4.2,
        wg_to_dicing=5.7,
        curve_max_edge=0.06,  # test value
        dicing_overlap_min=4.3,
        dicing_overlap_max=16.0,
        opening_min_width=38.0,
        opening_space=26.0,
        opening_min_area=1500.0,
        opening_in_line=4.1,
        opening_required_area=2300.0,
    )


def _make_assumptions() -> Assumptions:
    return Assumptions(
        pad_size=84.0,
        pad_pitch=156.0,
        opening_margin_extra=5.2,
        heater_width=2.2,
        via_pitch=1.1,
        patch_margin=0.7,
        facet_overlap=9.0,
        dicing_overlap_margin=2.0,
    )


@pytest.fixture
def fake_rules() -> Constraints:
    return _make_constraints()


@pytest.fixture
def fake_assumed() -> Assumptions:
    return _make_assumptions()


@pytest.fixture(autouse=True)
def _activate_fake_pdk(_generic_pdk):
    """Every test starts with the generic PDK (fake constants) active, whatever a previous test activated."""
    if gf.get_active_pdk().name != _generic_pdk.name:
        gf.clear_cache()  # Pdk.activate() keeps cells built under the previous PDK
    _generic_pdk.activate()


@pytest.fixture(autouse=True)
def _restore_pdk():
    """Whatever PDK a test activates (for example the real one), the PDK that was active before the test is active again afterwards."""
    try:
        previous = gf.get_active_pdk()
    except ValueError:
        previous = None
    yield
    if previous is not None and gf.get_active_pdk().name != previous.name:
        gf.clear_cache()  # Pdk.activate() keeps cells built under the other PDK
        previous.activate()
