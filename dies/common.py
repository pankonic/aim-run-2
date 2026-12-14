"""Helpers shared by the design scripts: the settings groups of the device factories (values are in configs/defaults.toml)."""

from layout import defaults
from layout.die import Frame

HEATER = defaults.HEATER_SETTINGS  # plain values of configs/defaults.toml
COUPLER = defaults.COUPLER_SETTINGS
CROSSING = defaults.CROSSING


def settings(bus: dict, coupler_length: float | None = None) -> dict:
    """The four settings dataclasses of the device factories from the shared tables and a bus table."""
    from layout.settings import BusSettings, CouplerSettings, CrossingSettings, HeaterSettings

    return {
        "bus": BusSettings(**{**bus, "end_width": defaults.EDGE_COUPLER["bus_width"]}),
        "heater": HeaterSettings(**HEATER),
        "coupler": CouplerSettings(
            **{**COUPLER, **({} if coupler_length is None else {"length": coupler_length})}
        ),
        "crossing": CrossingSettings(**CROSSING),
    }


def aim_frame() -> Frame:
    """The foundry chip frame of the local PDK folder: added to a die and checked on the written file."""
    from aim_run2_pdk.config import load_config
    from aim_run2_pdk.frame import add_frame, check_frame

    root = load_config()["AIM_PDK_ROOT"]
    return Frame(
        lambda die: add_frame(die, root),
        lambda path, tips: check_frame(path, root, expected_tips=tips),
    )
