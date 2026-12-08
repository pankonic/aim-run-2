"""Shared fixtures. Every number here is FAKE test data, deliberately not a foundry value."""

import gdsfactory as gf
import pytest

from pdk.rules import Assumptions, Rules

FAKE_LAYERS = {
    "WG": (11, 3),
    "DICE": (12, 3),
    "HM": (13, 3),
    "HV": (14, 3),
    "HL": (15, 3),
    "OP": (16, 3),
}


@pytest.fixture(scope="session", autouse=True)
def _generic_pdk():
    gf.gpdk.PDK.activate()


@pytest.fixture
def fake_rules() -> Rules:
    return Rules(
        wg_min_width=0.17,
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
        to_diam=5.7,
        diam_overlap_min=4.3,
        diam_overlap_max=16.0,
        opening_min_width=38.0,
        opening_space=26.0,
        opening_min_area=1500.0,
        opening_in_line=4.1,
        opening_required_area=2300.0,
    )


@pytest.fixture
def fake_assumed() -> Assumptions:
    return Assumptions(
        pad_size=84.0,
        pad_pitch=156.0,
        opening_margin_extra=5.2,
        heater_width=2.2,
        via_pitch=1.1,
        patch_margin=0.7,
        facet_overlap=9.0,
        diam_overlap_margin=2.0,
    )
