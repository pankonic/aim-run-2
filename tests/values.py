"""Labeled test values for the layout primitives: layout/ itself holds only the reference values in defaults.py.

The wrappers fill in these values so a test only names what it varies. All numbers here are test values,
not design values and not foundry values.
"""

from aim_run2_pdk import build_pdk
from layout import couplers, heaters, resonator
from layout.constraints import LayoutConstraints
from layout.settings import BusSettings, CouplerSettings, CrossingSettings, HeaterSettings
from tests.conftest import _fake_constants

COUPLER = {  # test value
    "tip_width": 0.2,  # test value
    "length": 300.0,  # test value
    "bus_width": 1.8,  # test value
    "access_length": 20.0,  # test value
    "label_offset": 15.0,  # test value
}
HEATER = {  # test value
    "lead_direction": "up",
    "via_array": (4, 4),  # test value
    "pad_clearance": 20.0,  # test value
    "lead_margin": 6.0,  # test value
    "pad_standoff": 12.0,  # test value
    "max_opening_deg": 90.0,  # test value
    "heater_offset": 0.0,  # test value
}


def edge_coupler(layer, **kw):
    return couplers.edge_coupler(layer, **{**COUPLER, **kw})


def ring_heater(layers, radius, ring_width, **kw):
    return heaters.ring_heater(layers, radius, ring_width, **{**HEATER, **kw})


def create_resonator(kind, radius, width, straight_length=0.0, **kw):  # test value
    return resonator.create_resonator(kind, radius, width, straight_length, **kw)


FAKE_LEVELS = {  # generic level names with fake numbers, not a foundry map
    "WG": (51, 3),
    "HEATER": (52, 3),
    "VIA": (53, 3),
    "PAD": (54, 3),
    "PAD_OPEN": (55, 3),
    "LABEL": (56, 3),
}
BUS_SET = BusSettings(
    overhang=50.0,  # test value
    headroom=8.0,  # test value
)
HEATER_SET = HeaterSettings(
    via_array=(4, 4),  # test value
    pad_clearance=20.0,  # test value
    lead_margin=6.0,  # test value
    pad_standoff=12.0,  # test value
    max_opening_deg=90.0,  # test value
    heater_width=2.2,  # test value
    pad_size=84.0,  # test value
    pad_pitch=156.0,  # test value
)
COUPLER_SET = CouplerSettings(
    tip_width=0.2,  # test value
    length=300.0,  # test value
    access_length=20.0,  # test value
    facet_overlap=9.0,  # test value
    dicing_margin=2.0,  # test value
    label_offset=15.0,  # test value
)
CROSSING_SET = CrossingSettings(
    bridge_clearance=10.0,  # test value
    coupling_margin=5.0,  # test value
    straight_extra=3.0,  # test value
)
SETTINGS = {"bus": BUS_SET, "heater": HEATER_SET, "coupler": COUPLER_SET, "crossing": CROSSING_SET}


def named_pdk():
    """A PDK with the generic level names on fake numbers and the fake constraint values (not activated)."""
    return build_pdk(FAKE_LEVELS, LayoutConstraints(**_fake_constants()), name="aim_fake")
