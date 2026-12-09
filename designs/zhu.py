"""Zhu Device 2 and Device 3: build with the real PDK and write GDS to out/designs/.

Run: `uv run python designs/zhu.py`. Every argument of `create_zhu_device` is written out below as (value, label), even when it equals
the factory default; a value that differs from the default says so. Labels: published (paper, page), simulated (run id), owner,
assumed, placeholder (not a design value). `parameters(device)` returns the keyword arguments for the factory.
"""

from pathlib import Path

from designs import common, sweeps
from designs.common import placeholders, settings, values, write_gds
from designs.manifest import write_manifest
from layout.zhu import create_zhu_device

OUT = Path(__file__).resolve().parent.parent / "out" / "designs"
BUS = {
    "overhang": (40.0, "assumed"),  # assumed value: differs from default (50)
    "headroom": (8.0, "assumed"),  # assumed value
}
DEVICES = {
    "dev2": {  # Zhu Device 2, high-power ultra-broadband (Z Fig. 2, p3-4)
        "name": ("Zhu Device 2", "published device name, Z p3"),
        "nr_radius": (225.726, "simulated: 750 nm thickness"),
        "rc_radius": (247.664, "simulated: 750 nm thickness"),
        "nr_width": (1.8, "published: Z p3"),
        "rc_width": (1.5, "published: Z p3"),
        "gap_rc_nr": (None, "the smallest allowed gap of the active PDK, resolved at run time"),
        "rc_bus_gap": (
            0.9,
            "simulated: FEM pulley scan, 750 nm film: wrap reaches the published Qe",
        ),
        "rc_bus_width": (1.3, "simulated: FEM pulley scan, 750 nm film"),
        "nr_bus_gap": (
            1.0,
            "simulated: FEM pulley scan, 750 nm film: wrap reaches the published Qe",
        ),
        "nr_bus_width": (1.4, "simulated: FEM pulley scan, 750 nm film"),
        "nr_wrap_angle": (
            34.5,
            "simulated: FEM pulley scan, 750 nm film: first angle where K reaches the target; Euler transitions not modelled",
        ),
        "rc_wrap_angle": (
            44.0,
            "simulated: FEM pulley scan, 750 nm film: first angle where K reaches the target; Euler transitions not modelled",
        ),
        "rc_bus_coupling": ("pulley", "owner: pulley for both devices"),
        # "rc_bus_coupling": ("point", "point coupler; needs rc_wrap_angle None"),
        "rc_bus_ii_clearance": (
            50.0,
            "assumed",
        ),
        "bend_radius": (60.0, "assumed"),
        "heater_rc": (True),
        "heater_nr": (True),
        "heater_offsets": (None, "computed from the heater-metal minimum space"),
        "fan_out": (True),
        "heater_lead_direction_rc": (
            "down",
            "owner: leads leave away from the own bus (Z Fig. 1c orientation)",
        ),
        "heater_lead_direction_nr": (
            "up",
            "owner: leads leave away from the own bus (Z Fig. 1c orientation)",
        ),
        "couplers": (True, "owner: four facet couplers"),
        "label_prefix": ("Z2", "assumed: label prefix of the device"),
    },
    "dev3": {  # Zhu Device 3, octave-spanning (Z Fig. 3, p5)
        "name": ("Zhu Device 3"),
        "nr_radius": (227.936, "simulated 750 nm thickness"),
        "rc_radius": (250.812, "simulated 750 nm thickness"),
        "nr_width": (3.4, "published: Z p4, Methods p8"),
        "rc_width": (1.8, "published: Z p4, Methods p8"),
        "gap_rc_nr": (None, "the smallest allowed gap of the active PDK, resolved at run time"),
        "rc_bus_gap": (
            0.7,
            "simulated: FEM pulley scan, 750 nm film: wrap reaches the published Qe",
        ),
        "rc_bus_width": (1.5, "simulated: FEM pulley scan, 750 nm film"),  # simulated value
        "nr_bus_gap": (
            0.8,
            "simulated: FEM pulley scan, 750 nm film: wrap reaches the published Qe",
        ),
        "nr_bus_width": (1.8, "simulated: FEM pulley scan, 750 nm film"),
        "nr_wrap_angle": (
            42.0,
            "simulated: FEM pulley scan, 750 nm film: first angle where K reaches the target; Euler transitions not modelled",
        ),
        "rc_wrap_angle": (
            35.5,
            "simulated: FEM pulley scan, 750 nm film: first angle where K reaches the target; Euler transitions not modelled",
        ),
        "rc_bus_coupling": ("pulley", "owner: pulley for both devices"),
        # "rc_bus_coupling": ("point", "point coupler; needs rc_wrap_angle None"),
        "rc_bus_ii_clearance": (
            50.0,
            "assumed (keeps the RC away from bus ii)",
        ),  # assumed value
        "bend_radius": (60.0, "assumed"),  # assumed value
        "heater_rc": (True, "assumed"),
        "heater_nr": (True, "assumed"),
        "heater_offsets": (None, "computed from the heater-metal minimum space"),
        "fan_out": (True, "assumed: leads fan out before crossing a bus"),
        "heater_lead_direction_rc": (
            "down",
            "owner: leads leave away from the own bus (Z Fig. 1c orientation)",
        ),
        "heater_lead_direction_nr": (
            "up",
            "owner: leads leave away from the own bus (Z Fig. 1c orientation)",
        ),
        "couplers": (True, "owner: four facet couplers"),
        "label_prefix": ("Z3", "assumed: label prefix of the device"),
    },
}


PUBLISHED_G_GHZ = {"dev2": 1.65, "dev3": 0.73}  # published: Z Methods p8 (G/2pi)
SWEEP_STEPS = {
    "dev2": 0.05,  # assumed value: first-pass sweep step, Zhu rows rise from the smallest allowed gap in steps of this size
    "dev3": 0.025,  # assumed value: first-pass sweep step, Dev 3 splitting range from the SAX analysis
}
SWEEP_COUNT = 5  # assumed value: points of the ring-ring sweep of one device


def ring_ring_sweep(device: str) -> dict:
    """The ring-ring sweep of the row of `device` and the predicted J/2pi at each point (generated at run time)."""
    points = sweeps.from_floor(SWEEP_STEPS[device], SWEEP_COUNT)
    return {
        "spacing_um": (
            points,
            "generated: smallest allowed gap of the active PDK, then steps of the row",
        ),
        "predicted_j_over_2pi_ghz": (
            [sweeps.predicted_j(f"zhu_{device}", g) for g in points],
            "simulated: interpolated FEM table",
        ),
        "published_g_over_2pi_ghz": (PUBLISHED_G_GHZ[device], "published: Z Methods p8"),
    }


def parameters(device: str) -> dict:
    """Keyword arguments of `create_zhu_device` for one device (values only; labels stay in the tables)."""
    table = DEVICES[device]
    return {
        **values(table),
        **settings(BUS),
        "placeholders": placeholders(table),
    }


def build(device: str):
    """One device; the PDK must be active."""
    return create_zhu_device(**parameters(device))


def make_device(device: str, ring_gap: float):
    """A device body for a die row: no facet couplers, the ring-ring gap given."""
    kw = parameters(device)
    kw.update({"couplers": False, "gap_rc_nr": ring_gap})
    return create_zhu_device(**kw)


def gaps_for(n: int, device: str = "dev2") -> list[float]:
    """The ring-ring gaps of a row of `n` devices: from the smallest allowed gap in steps of the row."""
    return sweeps.from_floor(SWEEP_STEPS[device], n)


def build_dev2():
    return build("dev2")


def build_dev3():
    return build("dev3")


# ZHU.gds: development die with the Zhu rows (never exported); rows bottom to top as (family, devices)
DIE = {
    "rows": [("zhu_dev2", 4)] * 3
    + [("zhu_dev3", 4)]
    * 3,  # assumed value: devices per row, three baseline repeats of each device
    "test": "lines",
    "lines": 2,
}


def main(out: Path = OUT) -> list[Path]:
    """The single devices (zhu_dev2.gds, zhu_dev3.gds) and the development die ZHU.gds."""
    from aim_run2_pdk import activate_pdk
    from designs import die

    activate_pdk()
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for device, table in DEVICES.items():
        path = out / f"zhu_{device}.gds"
        comp = build(device)
        write_gds(comp, path)
        write_manifest(
            out, path.stem, comp, family="zhu", variant=device,
            tables={"device": table, "ring_ring_sweep": ring_ring_sweep(device), "bus": BUS, "heater": common.HEATER, "coupler": common.COUPLER, "crossing": common.CROSSING},
            coupled={"i": ["rc"], "ii": ["nr"]},
        )  # fmt: skip
        print(path)
        paths.append(path)
    report = die.build_die("ZHU", DIE, out)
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
