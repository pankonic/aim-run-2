"""Helgason / Torres-Company devices (Device 1 and Device 2), reference and option A, with the real PDK.

Run: `uv run python designs/victor_torres.py`. Writes out/designs/victor_torres_dev1.gds (two buses, standard), _dev1_ref.gds (paper reference, one bus), _dev2.gds, _dev2_ref.gds.
Every argument of `create_victor_torres_device` is written out below as (value, label), even when it equals the factory default; a
value that differs from the default says so. Labels: published (paper, page), simulated (run id), owner, assumed, placeholder (not a
design value). The radii differ from the defaults (750 nm simulated, not the paper's 740 nm film). `parameters(device)` returns the
keyword arguments for the factory.
"""

from pathlib import Path

from designs import common
from designs.common import PLACEHOLDER, placeholders, settings, values
from designs.manifest import write_manifest
from layout.victor_torres import create_victor_torres_device

OUT = Path(__file__).resolve().parents[1] / "out" / "designs"
# Published parameters of the paper, provenance only: not used for geometry.
PUBLISHED = {
    "dev1": {
        "source": "H Methods PDF p9, FSRs H p995",  # H = Helgason et al., DOI 10.1038/s41566-023-01280-3
        "main_radius": 227.26,
        "aux_radius": 23.36,
        "gaps_ring_ring_main_bus_aux_bus": (0.45, 0.30, 0.67),
        "fsr_main_aux_ghz": (99.79, 967.0),
    },
    "dev2": {
        "source": "H Methods PDF p9",
        "main_radius": 455.02,
        "aux_radius": 46.62,
        "gaps_ring_ring_main_bus_aux_bus": (0.45, 0.35, 0.70),
        "fsr_main_aux_ghz": (49.86, 486.5),
    },
}
BUS = {
    "overhang": (50.0, "assumed"),  # assumed value
    "headroom": (8.0, "assumed"),  # assumed value
}
DEVICES = {
    "dev1": {
        "name": (
            "Device 1, main FSR about 100 GHz (owner target regime)",
            "published device name, H Methods PDF p9",
        ),
        "main_radius": (
            225.692,
            "simulated 100 GHz target",
        ),  # differs from default: 750 nm simulated radius
        "aux_radius": (
            23.111,
            "simulated 750 nm thickness",
        ),  # differs from default: 750 nm simulated radius
        "main_width": (1.8, "published: H Methods PDF p9"),
        "aux_width": (1.8, "published: H Methods PDF p9"),
        "gap_ring_ring": (
            0.45,
            PLACEHOLDER,
        ),  # placeholder (not a design value): H p9 value at 740 nm, not re-derived
        "gap_main_bus": (
            0.3,
            PLACEHOLDER,
        ),  # placeholder (not a design value): H p9 value at 740 nm, not re-derived
        "gap_aux_bus": (
            0.67,
            PLACEHOLDER,
        ),  # placeholder (not a design value): H p9 value at 740 nm, not re-derived
        "bus_width": (1.2, PLACEHOLDER),  # placeholder (not a design value)
        "second_bus": (
            True,
            "owner: a bus for each ring; bus i couples both rings, bus ii the main ring only",
        ),
        "gap_second_bus": (0.5, PLACEHOLDER),  # placeholder (not a design value)
        "second_bus_width": (None, "same as bus_width"),
        "heater_main": (True, "assumed"),
        "heater_aux": (True, "assumed"),
        "heater_offsets": (None, "computed from the heater-metal minimum space"),
        "fan_out": (True),
        "heater_lead_direction_main": ("up", "assumed"),
        "heater_lead_direction_aux": ("down", "assumed"),
        "couplers": (True, "owner: facet couplers"),
        "label_prefix": ("", "owner: no labels until the device is placed on a die"),
    },
    "dev1_ref": {
        "name": (
            "Device 1, main FSR about 100 GHz (owner target regime), paper reference (one bus)",
            "published device name, H Methods PDF p9",
        ),
        "main_radius": (
            225.692,
            "simulated 100 GHz target",
        ),  # differs from default: 750 nm simulated radius
        "aux_radius": (
            23.111,
            "simulated 750 nm thickness",
        ),  # differs from default: 750 nm simulated radius
        "main_width": (1.8, "published: H Methods PDF p9"),
        "aux_width": (1.8, "published: H Methods PDF p9"),
        "gap_ring_ring": (
            0.45,
            PLACEHOLDER,
        ),  # placeholder (not a design value): H p9 value at 740 nm, not re-derived
        "gap_main_bus": (
            0.3,
            PLACEHOLDER,
        ),  # placeholder (not a design value): H p9 value at 740 nm, not re-derived
        "gap_aux_bus": (
            0.67,
            PLACEHOLDER,
        ),  # placeholder (not a design value): H p9 value at 740 nm, not re-derived
        "bus_width": (1.2, PLACEHOLDER),  # placeholder (not a design value)
        "second_bus": (False, "reference: published topology (differs from default)"),
        "gap_second_bus": (None, "not used: no second bus (differs from default)"),
        "second_bus_width": (None, "not used: no second bus"),
        "heater_main": (True),
        "heater_aux": (True),
        "heater_offsets": (None, "computed from the heater-metal minimum space"),
        "fan_out": (True),
        "heater_lead_direction_main": ("up", "assumed"),
        "heater_lead_direction_aux": ("down", "assumed"),
        "couplers": (True, "owner: facet couplers"),
        "label_prefix": ("", "owner: no labels until the device is placed on a die"),
    },
    "dev2": {
        "name": (
            "Device 2, main FSR about 50 GHz (different regime than the 100 GHz target)",
            "published device name, H Methods PDF p9",
        ),
        "main_radius": (
            452.749,
            "simulated 750 nm thickness",
        ),  # differs from default: 750 nm simulated radius
        "aux_radius": (
            46.304,
            "simulated 750 nm thickness",
        ),  # differs from default: 750 nm simulated radius
        "main_width": (1.8, "published: H Methods PDF p9"),
        "aux_width": (1.8, "published: H Methods PDF p9"),
        "gap_ring_ring": (
            0.45,
            PLACEHOLDER,
        ),  # placeholder (not a design value): H p9 value at 740 nm, not re-derived
        "gap_main_bus": (
            0.35,
            PLACEHOLDER,
        ),  # placeholder (not a design value): H p9 value at 740 nm, not re-derived
        "gap_aux_bus": (
            0.7,
            PLACEHOLDER,
        ),  # placeholder (not a design value): H p9 value at 740 nm, not re-derived
        "bus_width": (1.2, PLACEHOLDER),  # placeholder (not a design value)
        "second_bus": (
            True,
            "owner: a bus for each ring; bus i couples both rings, bus ii the main ring only",
        ),
        "gap_second_bus": (0.5, PLACEHOLDER),  # placeholder (not a design value)
        "second_bus_width": (None, "same as bus_width"),
        "heater_main": (True),
        "heater_aux": (True),
        "heater_offsets": (None, "computed from the heater-metal minimum space"),
        "fan_out": (True),
        "heater_lead_direction_main": ("up", "assumed"),
        "heater_lead_direction_aux": ("down", "assumed"),
        "couplers": (True, "owner: facet couplers"),
        "label_prefix": ("", "owner: no labels until the device is placed on a die"),
    },
    "dev2_ref": {
        "name": (
            "Device 2, main FSR about 50 GHz (different regime than the 100 GHz target), paper reference (one bus)",
            "published device name, H Methods PDF p9",
        ),
        "main_radius": (
            452.749,
            "simulated 750 nm thickness",
        ),  # differs from default: 750 nm simulated radius
        "aux_radius": (
            46.304,
            "simulated 750 nm thickness",
        ),  # differs from default: 750 nm simulated radius
        "main_width": (1.8, "published: H Methods PDF p9"),
        "aux_width": (1.8, "published: H Methods PDF p9"),
        "gap_ring_ring": (
            0.45,
            PLACEHOLDER,
        ),  # placeholder (not a design value): H p9 value at 740 nm, not re-derived
        "gap_main_bus": (
            0.35,
            PLACEHOLDER,
        ),  # placeholder (not a design value): H p9 value at 740 nm, not re-derived
        "gap_aux_bus": (
            0.7,
            PLACEHOLDER,
        ),  # placeholder (not a design value): H p9 value at 740 nm, not re-derived
        "bus_width": (1.2, PLACEHOLDER),  # placeholder (not a design value)
        "second_bus": (False, "reference: published topology (differs from default)"),
        "gap_second_bus": (None, "not used: no second bus (differs from default)"),
        "second_bus_width": (None, "not used: no second bus"),
        "heater_main": (True),
        "heater_aux": (True),
        "heater_offsets": (None, "computed from the heater-metal minimum space"),
        "fan_out": (True),
        "heater_lead_direction_main": ("up", "assumed"),
        "heater_lead_direction_aux": ("down", "assumed"),
        "couplers": (True, "owner: facet couplers"),
        "label_prefix": ("", "owner: no labels until the device is placed on a die"),
    },
}


def parameters(device: str) -> dict:
    """Keyword arguments of `create_victor_torres_device` for one device key (dev1, dev1_ref, dev2, dev2_ref)."""
    table = DEVICES[device]
    return {**values(table), **settings(BUS), "placeholders": placeholders(table)}


def build(device: str):
    """One device with heaters on both rings; the PDK must be active."""
    return create_victor_torres_device(**parameters(device))


def build_all() -> dict:
    return {f"victor_torres_{k}": build(k) for k in DEVICES}


def main(out_dir: Path = OUT) -> list[Path]:
    from aim_run2_pdk import activate_pdk

    activate_pdk()
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, comp in build_all().items():
        path = out_dir / f"{name}.gds"
        comp.write_gds(path)
        device = name.removeprefix("victor_torres_")
        write_manifest(
            out_dir, name, comp, family="victor_torres", variant=device,
            tables={"device": DEVICES[device], "bus": BUS, "heater": common.HEATER, "coupler": common.COUPLER, "crossing": common.CROSSING},
            coupled={"i": ["main", "aux"], "ii": ["main"]},
        )  # fmt: skip
        paths.append(path)
        print(path)
    return paths


if __name__ == "__main__":
    main()
