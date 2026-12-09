"""Settings shared by the design scripts (value, label): every field of the settings groups, written out.

Labels: published (paper, page), simulated (run id), owner, assumed, placeholder (not a design value). A value of None for a pad,
heater or facet setting means "the active PDK's assumption" (those stay in the ignored local configuration, not in Git).
"""

import kfactory as kf

MAX_RECORD_BYTES = 0x7FFF  # a GDS record length is a signed 16-bit field in some readers
VERTEX_LIMIT = (
    4000  # vertices per polygon record: 4000 points of 8 bytes stay below the record limit
)


def write_gds(component, path):
    """Write a component with a polygon vertex limit, so no GDS record exceeds the signed 16-bit length."""
    options = kf.save_layout_options()
    options.gds2_max_vertex_count = VERTEX_LIMIT
    return component.write_gds(path, save_options=options)


PLACEHOLDER = "placeholder (not a design value)"
ASSUMED_PDK = "assumed, active PDK assumption"

HEATER = {
    "via_array": ((4, 4), "assumed"),  # assumed value
    "pad_clearance": (20.0, "assumed"),  # assumed value
    "lead_margin": (6.0, "assumed"),  # assumed value
    "pad_standoff": (12.0, "assumed"),  # assumed value
    "max_opening_deg": (90.0, "assumed"),  # assumed value
    "heater_width": (None, ASSUMED_PDK),
    "pad_size": (None, ASSUMED_PDK),
    "pad_pitch": (None, ASSUMED_PDK),
}
COUPLER = {
    "tip_width": (0.2, "owner"),  # owner value: inverse-taper tip
    "length": (300.0, "owner"),  # owner value: taper length
    "access_length": (20.0, "assumed"),  # assumed value
    "facet_overlap": (None, ASSUMED_PDK),
    "dicing_margin": (None, ASSUMED_PDK),
    "label_offset": (15.0, "assumed"),  # assumed value
}
CROSSING = {
    "bridge_clearance": (10.0, "assumed, heater height unknown"),  # assumed value
    "coupling_margin": (5.0, "assumed"),  # assumed value
    "straight_extra": (3.0, "assumed"),  # assumed value
}


def split(entry) -> tuple:
    """(value, label) of a table entry; an entry without a label is a bare value (label "")."""
    if isinstance(entry, tuple) and len(entry) == 2 and isinstance(entry[1], str):
        return entry
    return entry, ""


def values(table: dict) -> dict:
    """The values of a table of (value, label) entries or bare values."""
    return {k: split(v)[0] for k, v in table.items()}


def placeholders(table: dict) -> tuple[str, ...]:
    """Names whose label starts with 'placeholder'."""
    return tuple(k for k, v in table.items() if split(v)[1].startswith("placeholder"))


def settings(bus: dict) -> dict:
    """The four settings dataclasses of the device factories from the shared tables and a bus table."""
    from layout.settings import BusSettings, CouplerSettings, CrossingSettings, HeaterSettings

    return {
        "bus": BusSettings(**values(bus)),
        "heater": HeaterSettings(**values(HEATER)),
        "coupler": CouplerSettings(**values(COUPLER)),
        "crossing": CrossingSettings(**values(CROSSING)),
    }
