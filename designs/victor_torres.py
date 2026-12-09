"""Helgason / Torres-Company devices (Device 1 and Device 2), reference and option A, with the real PDK.

Run: `uv run python designs/victor_torres.py`. Writes out/designs/victor_torres_dev1.gds (two buses, standard), _dev1_ref.gds (paper reference, one bus), _dev2.gds, _dev2_ref.gds.
Every argument of `create_victor_torres_device` is written out below as (value, label), even when it equals the factory default; a
value that differs from the default says so. Labels: published (paper, page), simulated (run id), owner, assumed, placeholder (not a
design value). Radii and widths are the paper's; the bus gaps are the 750 nm gaps that reproduce the published external Q. `parameters(device)` returns the
keyword arguments for the factory.
"""

from pathlib import Path

from designs import common, sweeps
from designs.common import placeholders, settings, values, write_gds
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
        "main_radius": (227.26, "published: H Methods PDF p9"),
        "aux_radius": (23.36, "published: H Methods PDF p9"),
        "main_width": (1.8, "published: H Methods PDF p9"),
        "aux_width": (1.8, "published: H Methods PDF p9"),
        "gap_ring_ring": (0.45, "published: H Methods PDF p9, reference value of the row sweep"),
        "gap_main_bus": (0.415, "simulated: gap for published Qe at 750 nm (Helgason Methods p9)"),
        "gap_aux_bus": (0.825, "simulated: gap for published Qe at 750 nm (Helgason Methods p9)"),
        "bus_width": (1.8, "simulated: bus width of the coupling runs, equal to the ring width"),
        "second_bus": (
            True,
            "owner: a bus for each ring; bus i couples both rings, bus ii the main ring only",
        ),
        "gap_second_bus": (
            0.415,
            "simulated: same Qe as the main bus (symmetric drop), design choice",
        ),
        "second_bus_width": (None, "same as bus_width"),
        "heater_main": (True, "assumed"),
        "heater_aux": (True, "assumed"),
        "heater_offsets": (None, "computed from the heater-metal minimum space"),
        "fan_out": (True),
        "heater_lead_direction_main": ("up", "assumed"),
        "heater_lead_direction_aux": ("down", "assumed"),
        "couplers": (True, "owner: facet couplers"),
        "label_prefix": ("", "assumed: no labels until the device is placed on a die"),
    },
    "dev1_ref": {
        "name": (
            "Device 1, main FSR about 100 GHz (owner target regime), paper reference (one bus)",
            "published device name, H Methods PDF p9",
        ),
        "main_radius": (227.26, "published: H Methods PDF p9"),
        "aux_radius": (23.36, "published: H Methods PDF p9"),
        "main_width": (1.8, "published: H Methods PDF p9"),
        "aux_width": (1.8, "published: H Methods PDF p9"),
        "gap_ring_ring": (0.45, "published: H Methods PDF p9, reference value of the row sweep"),
        "gap_main_bus": (0.415, "simulated: gap for published Qe at 750 nm (Helgason Methods p9)"),
        "gap_aux_bus": (0.825, "simulated: gap for published Qe at 750 nm (Helgason Methods p9)"),
        "bus_width": (1.8, "simulated: bus width of the coupling runs, equal to the ring width"),
        "second_bus": (False, "reference: published topology (differs from default)"),
        "gap_second_bus": (None, "not used: no second bus"),
        "second_bus_width": (None, "not used: no second bus"),
        "heater_main": (True),
        "heater_aux": (True),
        "heater_offsets": (None, "computed from the heater-metal minimum space"),
        "fan_out": (True),
        "heater_lead_direction_main": ("up", "assumed"),
        "heater_lead_direction_aux": ("down", "assumed"),
        "couplers": (True, "owner: facet couplers"),
        "label_prefix": ("", "assumed: no labels until the device is placed on a die"),
    },
    "dev2": {
        "name": (
            "Device 2, main FSR about 50 GHz (different regime than the 100 GHz target)",
            "published device name, H Methods PDF p9",
        ),
        "main_radius": (455.02, "published: H Methods PDF p9"),
        "aux_radius": (46.62, "published: H Methods PDF p9"),
        "main_width": (1.8, "published: H Methods PDF p9"),
        "aux_width": (1.8, "published: H Methods PDF p9"),
        "gap_ring_ring": (0.45, "published: H Methods PDF p9, reference value of the row sweep"),
        "gap_main_bus": (0.46, "simulated: gap for published Qe at 750 nm (Helgason Methods p9)"),
        "gap_aux_bus": (0.82, "simulated: gap for published Qe at 750 nm (Helgason Methods p9)"),
        "bus_width": (1.8, "simulated: bus width of the coupling runs, equal to the ring width"),
        "second_bus": (
            True,
            "owner: a bus for each ring; bus i couples both rings, bus ii the main ring only",
        ),
        "gap_second_bus": (
            0.46,
            "simulated: same Qe as the main bus (symmetric drop), design choice",
        ),
        "second_bus_width": (None, "same as bus_width"),
        "heater_main": (True),
        "heater_aux": (True),
        "heater_offsets": (None, "computed from the heater-metal minimum space"),
        "fan_out": (True),
        "heater_lead_direction_main": ("up", "assumed"),
        "heater_lead_direction_aux": ("down", "assumed"),
        "couplers": (True, "owner: facet couplers"),
        "label_prefix": ("", "assumed: no labels until the device is placed on a die"),
    },
    "dev2_ref": {
        "name": (
            "Device 2, main FSR about 50 GHz (different regime than the 100 GHz target), paper reference (one bus)",
            "published device name, H Methods PDF p9",
        ),
        "main_radius": (455.02, "published: H Methods PDF p9"),
        "aux_radius": (46.62, "published: H Methods PDF p9"),
        "main_width": (1.8, "published: H Methods PDF p9"),
        "aux_width": (1.8, "published: H Methods PDF p9"),
        "gap_ring_ring": (0.45, "published: H Methods PDF p9, reference value of the row sweep"),
        "gap_main_bus": (0.46, "simulated: gap for published Qe at 750 nm (Helgason Methods p9)"),
        "gap_aux_bus": (0.82, "simulated: gap for published Qe at 750 nm (Helgason Methods p9)"),
        "bus_width": (1.8, "simulated: bus width of the coupling runs, equal to the ring width"),
        "second_bus": (False, "reference: published topology (differs from default)"),
        "gap_second_bus": (None, "not used: no second bus"),
        "second_bus_width": (None, "not used: no second bus"),
        "heater_main": (True),
        "heater_aux": (True),
        "heater_offsets": (None, "computed from the heater-metal minimum space"),
        "fan_out": (True),
        "heater_lead_direction_main": ("up", "assumed"),
        "heater_lead_direction_aux": ("down", "assumed"),
        "couplers": (True, "owner: facet couplers"),
        "label_prefix": ("", "assumed: no labels until the device is placed on a die"),
    },
}


SWEEP_REFERENCE = 0.45  # published: H Methods PDF p9 (ring-ring gap of both devices)
SWEEP_STEP = 0.025  # assumed value: step of the row sweep
SWEEP_COUNT = 5  # assumed value: points of the ring-ring sweep of one device
PUBLISHED_SHIFT_GHZ = {
    "dev1": 0.735,
    "dev2": 0.44,
}  # published: H Methods PDF p9 (measured resonance shift)


def ring_ring_sweep(device: str) -> dict:
    """The ring-ring sweep of the row of `device` and the predicted J/2pi at each point (generated at run time)."""
    base = device.split("_")[0]
    points = sweeps.around(SWEEP_REFERENCE, SWEEP_STEP, SWEEP_COUNT)
    return {
        "spacing_um": (
            points,
            "generated: published reference in the middle, points below the smallest allowed gap dropped",
        ),
        "predicted_j_over_2pi_ghz": (
            [sweeps.predicted_j(f"torres_{base}", g) for g in points],
            "simulated: interpolated FEM table",
        ),
        "published_measured_shift_ghz": (PUBLISHED_SHIFT_GHZ[base], "published: H Methods PDF p9"),
    }


def parameters(device: str) -> dict:
    """Keyword arguments of `create_victor_torres_device` for one device key (dev1, dev1_ref, dev2, dev2_ref)."""
    table = DEVICES[device]
    return {**values(table), **settings(BUS), "placeholders": placeholders(table)}


def build(device: str):
    """One device with heaters on both rings; the PDK must be active."""
    return create_victor_torres_device(**parameters(device))


def make_device(device: str, ring_gap: float):
    """A device body for a die row: no facet couplers, the ring-ring gap given."""
    kw = parameters(device)
    kw.update({"couplers": False, "gap_ring_ring": ring_gap})
    return create_victor_torres_device(**kw)


def gaps_for(n: int) -> list[float]:
    """The ring-ring gaps of a row of `n` devices: centred on the published reference gap."""
    return sweeps.window(SWEEP_REFERENCE, SWEEP_STEP, n)


def build_all() -> dict:
    return {f"victor_torres_{k}": build(k) for k in DEVICES}


# VICTOR_TORRES.gds: development die with the Torres rows (never exported); rows bottom to top as (family, devices)
DIE = {
    "rows": [("torres_dev1", 5)] * 2
    + [("torres_dev1_ref", 5)] * 3
    + [("torres_dev2", 4)],  # assumed value: devices per row
    "test": "lines",
    "lines": 2,
}


def main(out_dir: Path = OUT) -> list[Path]:
    """The single devices (victor_torres_*.gds) and the development die VICTOR_TORRES.gds."""
    from aim_run2_pdk import activate_pdk
    from designs import die

    activate_pdk()
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, comp in build_all().items():
        path = out_dir / f"{name}.gds"
        write_gds(comp, path)
        device = name.removeprefix("victor_torres_")
        write_manifest(
            out_dir, name, comp, family="victor_torres", variant=device,
            tables={"device": DEVICES[device], "ring_ring_sweep": ring_ring_sweep(device), "published": PUBLISHED[device.split("_")[0]], "bus": BUS, "heater": common.HEATER, "coupler": common.COUPLER, "crossing": common.CROSSING},
            coupled={"i": ["main", "aux"], "ii": ["main"]},
        )  # fmt: skip
        paths.append(path)
        print(path)
    report = die.build_die("VICTOR_TORRES", DIE, out_dir)
    print(
        report["name"],
        report["placed_per_family"],
        "slots",
        report["slots_per_side"],
        report["check"],
    )
    return paths


if __name__ == "__main__":
    main()
