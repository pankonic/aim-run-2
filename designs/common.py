"""Helpers shared by the design scripts: GDS writing and the settings groups of the device factories (values are in configs/defaults.toml)."""

import kfactory as kf

from layout import defaults

MAX_RECORD_BYTES = 0x7FFF  # a GDS record length is a signed 16-bit field in some readers
VERTEX_LIMIT = (
    4000  # vertices per polygon record: 4000 points of 8 bytes stay below the record limit
)


def write_gds(component, path):
    """Write a component with a polygon vertex limit, so no GDS record exceeds the signed 16-bit length."""
    options = kf.save_layout_options()
    options.gds2_max_vertex_count = VERTEX_LIMIT
    return component.write_gds(path, save_options=options)


HEATER = defaults.HEATER_SETTINGS  # plain values of configs/defaults.toml
COUPLER = defaults.COUPLER_SETTINGS
CROSSING = defaults.CROSSING


def settings(bus: dict) -> dict:
    """The four settings dataclasses of the device factories from the shared tables and a bus table."""
    from layout.settings import BusSettings, CouplerSettings, CrossingSettings, HeaterSettings

    return {
        "bus": BusSettings(**bus),
        "heater": HeaterSettings(**HEATER),
        "coupler": CouplerSettings(**COUPLER),
        "crossing": CrossingSettings(**CROSSING),
    }
