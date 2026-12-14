"""Helgason / Torres-Company devices (Device 1 and Device 2, two buses each) with the real PDK.

Run: `uv run python dies/victor_torres.py`. Writes out/gds/victor_torres_design1.gds (two buses) and the die VICTOR_TORRES.gds.
The values are in configs/victor_torres.toml (each with its source as a comment); `parameters(device)` returns the keyword arguments for
the factory.
"""

from pathlib import Path

from configs import load
from dies import common
from dies.common import settings
from layout import defaults, die, sweeps
from layout.gds_io import write_gds
from layout.manifest import write_manifest
from layout.rows import TORRES_DUAL
from layout.victor_torres import create_victor_torres_device

OUT = Path(__file__).resolve().parents[1] / "out" / "gds"
_CONFIG = load("victor_torres")
BUS = _CONFIG["bus"]
DEVICES = {"design1": _CONFIG["design1"]}
SWEEP_REFERENCE = _CONFIG["sweep"]["reference"]
SWEEP_STEP = _CONFIG["sweep"]["step"]
SWEEP_COUNT = _CONFIG["sweep"]["count"]


def ring_ring_sweep(device: str) -> dict:
    """The ring-ring sweep of the row of `device` and the predicted J/2pi at each point (generated at run time)."""
    points = sweeps.around(SWEEP_REFERENCE, SWEEP_STEP, SWEEP_COUNT)
    return {
        "spacing_um": points,  # generated: published reference in the middle, points below the smallest allowed gap dropped
        "predicted_j_over_2pi_ghz": [
            sweeps.predicted_j(f"torres_{device}", g) for g in points
        ],  # simulated: interpolated FEM table
        "published_measured_shift_ghz": DEVICES[device]["published_shift_ghz"],
    }


def parameters(device: str) -> dict:
    """Keyword arguments of `create_victor_torres_device` for one device key (design1)."""
    table = DEVICES[device]
    return {
        **defaults.arguments(table, defaults.TORRES_NAMES),
        **settings(BUS, _CONFIG["die"].get("edge_taper")),
    }


def build(device: str):
    """One device with heaters on both rings; the PDK must be active."""
    return create_victor_torres_device(**parameters(device))


def make_device(device: str, ring_gap: float, row_gap: float | None = None):
    """A device body for a die row: no facet couplers, the ring-ring gap given; `row_gap` is the main-bus gap of the row (bus ii follows)."""
    kw = parameters(device)
    kw.update({"couplers": False, "gap_ring_ring": ring_gap})
    if row_gap is not None:
        kw.update({"gap_main_bus": row_gap, "gap_second_bus": row_gap})
    return create_victor_torres_device(**kw)


def gaps_for(n: int) -> list[float]:
    """The ring-ring gaps of a row of `n` devices: centred on the published reference gap."""
    return sweeps.window(SWEEP_REFERENCE, SWEEP_STEP, n)


def build_all() -> dict:
    return {f"victor_torres_{k}": build(k) for k in DEVICES}


DIE = _CONFIG["die"]  # VICTOR_TORRES.gds: die with the Torres rows (never exported)

for _device in DEVICES:  # the families and coupling tables the rows of this die use
    die.register_family(f"torres_{_device}", TORRES_DUAL, make_device, _device, gaps_for)
    sweeps.register_coupling(
        f"torres_{_device}",
        _CONFIG["coupling"][_device]["spacing_um"],
        _CONFIG["coupling"][_device]["j_over_2pi_ghz"],
    )


def main(out_dir: Path = OUT) -> list[Path]:
    """The single devices (victor_torres_*.gds) and the development die VICTOR_TORRES.gds."""
    from aim_run2_pdk import activate_pdk

    activate_pdk()
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for name, comp in build_all().items():
        path = out_dir / f"{name}.gds"
        write_gds(comp, path)
        device = name.removeprefix("victor_torres_")
        write_manifest(
            out_dir, name, comp, family="victor_torres", variant=device,
            tables={"device": DEVICES[device], "ring_ring_sweep": ring_ring_sweep(device), "bus": BUS, "heater": common.HEATER, "coupler": common.COUPLER, "crossing": common.CROSSING},
            coupled={"i": ["main", "aux"], "ii": ["main"]},
        )  # fmt: skip
        paths.append(path)
        print(path)
    report = die.build_die("VICTOR_TORRES", DIE, out_dir, frame=common.aim_frame())
    print(
        report["name"],
        report["placed_per_family"],
        "slots",
        report["slots_per_side"],
        report["check"],
    )
    return paths


if __name__ == "__main__":
    import sys

    main()
    if (
        "--view" in sys.argv
    ):  # open the die in KLayout (layers, full hierarchy); the window follows later rebuilds
        from aim_run2_pdk.viewer import view

        view(OUT / "VICTOR_TORRES.gds")
