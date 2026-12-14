"""Zhu Device 2 and Device 3: build with the real PDK and write GDS to out/gds/.

Run: `uv run python dies/zhu.py`. The values are in configs/zhu.toml (each with its source as a comment); `parameters(device)` returns the
keyword arguments for the factory.
"""

from pathlib import Path

from configs import load
from dies import common
from dies.common import settings
from layout import defaults, die, sweeps
from layout.gds_io import write_gds
from layout.manifest import write_manifest
from layout.rows import ZHU_DUAL
from layout.zhu import create_zhu_device

OUT = Path(__file__).resolve().parent.parent / "out" / "gds"
_CONFIG = load("zhu")
BUS = _CONFIG["bus"]
DEVICES = {k: _CONFIG[k] for k in ("design1", "design2")}
SWEEP_CENTRES = {d: _CONFIG["sweep"][f"centre_{d}"] for d in DEVICES}
SWEEP_STEPS = {d: _CONFIG["sweep"][f"step_{d}"] for d in DEVICES}
SWEEP_COUNT = _CONFIG["sweep"]["count"]


def ring_ring_sweep(device: str) -> dict:
    """The ring-ring sweep of the row of `device` and the predicted J/2pi at each point (generated at run time)."""
    points = gaps_for(SWEEP_COUNT, device)
    return {
        "spacing_um": points,  # generated: centred on the published splitting, shifted up by whole steps above the smallest allowed gap
        "predicted_j_over_2pi_ghz": [
            sweeps.predicted_j(f"zhu_{device}", g) for g in points
        ],  # simulated: interpolated FEM table
        "published_g_over_2pi_ghz": DEVICES[device]["published_g_ghz"],
    }


def parameters(device: str) -> dict:
    """Keyword arguments of `create_zhu_device` for one device ."""
    table = DEVICES[device]
    return {
        **defaults.arguments(table, defaults.ZHU_NAMES),
        **settings(BUS, _CONFIG["die"].get("edge_taper")),
    }


def build(device: str):
    """One device; the PDK must be active."""
    return create_zhu_device(**parameters(device))


def make_device(device: str, ring_gap: float, row_gap: float | None = None):
    """A device body for a die row: no facet couplers, the ring-ring gap given; `row_gap` is the NR-to-bus gap of the row."""
    kw = parameters(device)
    kw.update({"couplers": False, "gap_rc_nr": ring_gap})
    if row_gap is not None:
        kw["nr_bus_gap"] = row_gap
    return create_zhu_device(**kw)


def gaps_for(n: int, device: str = "design1") -> list[float]:
    """The ring-ring gaps of a row of `n` devices: around the published splitting, shifted up by whole steps where it would go below
    the smallest allowed gap."""
    return sweeps.window(SWEEP_CENTRES[device], SWEEP_STEPS[device], n)


def build_design1():
    return build("design1")


def build_design2():
    return build("design2")


DIE = _CONFIG["die"]  # ZHU.gds: die with the Zhu rows (never exported)

for _device in DEVICES:  # the families and coupling tables the rows of this die use
    die.register_family(
        f"zhu_{_device}", ZHU_DUAL, make_device, _device, lambda n, d=_device: gaps_for(n, d)
    )
    sweeps.register_coupling(
        f"zhu_{_device}",
        _CONFIG["coupling"][_device]["spacing_um"],
        _CONFIG["coupling"][_device]["j_over_2pi_ghz"],
    )


def main(out: Path = OUT) -> list[Path]:
    """The single devices (zhu_design1.gds, zhu_design2.gds) and the die ZHU.gds."""
    from aim_run2_pdk import activate_pdk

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
    report = die.build_die("ZHU", DIE, out, frame=common.aim_frame())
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

        view(OUT / "ZHU.gds")
