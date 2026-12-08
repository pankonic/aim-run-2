"""Run the SAX analysis on the manifests of the dies: CSV summaries and plots in out/analysis (ignored). Every result is a prediction.

Run: `uv run python -m analysis.run`. Needs the manifests written by the die scripts.
"""

import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from analysis import inputs, models, simulate

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out" / "analysis"
DESIGNS = ROOT / "out" / "designs"
DIES = ("ZHU", "VICTOR_TORRES", "AIM_RUN_2_V1", "AIM_RUN_2_V2")


def devices_of(manifest: dict) -> list[dict]:
    """One entry per placed device: family, ring-ring spacing and predicted coupling, from the coupler rows."""
    seen: dict[tuple, dict] = {}
    for c in manifest["couplers"]:
        if "ring_ring_um" not in c:
            continue
        seen.setdefault((c["row"], c["device_index"], c["family"]), c)
    return [
        {
            "row": k[0],
            "index": k[1],
            "family": k[2],
            "ring_ring_um": v["ring_ring_um"],
            "j_ghz": v["predicted_j_over_2pi_ghz"],
        }
        for k, v in seen.items()
    ]


def run_die(name: str, out: Path = OUT, q0_values=inputs.Q0_SWEEP) -> dict:
    manifest = json.loads((DESIGNS / f"{name}.manifest.json").read_text(encoding="utf8"))
    out.mkdir(parents=True, exist_ok=True)
    zhu_model = models.build(models.zhu_netlist())
    torres_model = models.build(models.torres_netlist())
    rows = []
    for dev in devices_of(manifest):
        fam = dev["family"]
        if dev["j_ghz"] is None:
            continue
        for q0 in q0_values:
            if fam.startswith("zhu"):
                key = fam.split("_")[1]
                m = simulate.zhu_metrics(key, dev["j_ghz"], q0, zhu_model)
                h = simulate.heater_alignment(key, dev["j_ghz"], q0, zhu_model)
                rows.append(
                    {
                        **dev,
                        "q0": q0,
                        **m,
                        "heater_best_phase_rad": h["best_phase_rad"],
                        "heater_half_range_rad": h["half_range_rad"],
                    }
                )
            elif not fam.endswith("ref"):
                key = fam.split("_")[1]
                m = simulate.torres_shift(key, dev["j_ghz"], q0, torres_model)
                rows.append(
                    {
                        **dev,
                        "q0": q0,
                        **m,
                        "published_shift_ghz": inputs.TORRES[key]["published_shift_ghz"],
                    }
                )
    paths = []
    for c in manifest["couplers"]:
        if c.get("route_length_um"):
            paths.append(
                {
                    "label": c["label"],
                    "side": c["side"],
                    **simulate.path_loss_db(
                        c["route_length_um"], c["bends"], c["crossings_on_bus"]
                    ),
                }
            )
    for stem, table in (("summary", rows), ("paths", paths)):
        if table:
            with (out / f"{name}_{stem}.csv").open("w", newline="", encoding="utf8") as fh:
                writer = csv.DictWriter(fh, fieldnames=sorted({k for r in table for k in r}))
                writer.writeheader()
                writer.writerows(table)
    return {"die": name, "points": len(rows), "paths": len(paths), "rows": rows, "path_rows": paths}


def plot_examples(out: Path = OUT) -> list[Path]:
    """Spectra of one device per family at the middle intrinsic Q, and the test-ring spectra (predicted)."""
    out.mkdir(parents=True, exist_ok=True)
    written = []
    q0 = inputs.Q0_SWEEP[1]
    zhu_model = models.build(models.zhu_netlist())
    torres_model = models.build(models.torres_netlist())
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for ax, dev, j in zip(
        axes, ("dev2", "dev3"), (1.357, 0.526), strict=True
    ):  # simulated J/2pi of the first sweep points (FEM, 750 nm)
        wls = simulate.wavelengths(0.4, 1601)
        sp = simulate.spectrum(
            zhu_model, simulate.zhu_settings(dev, j, q0), wls, "in", ["thru", "drop"]
        )
        x = simulate.to_ghz(wls)
        ax.plot(x, 10 * np.log10(sp["thru"] + 1e-12), label="through (bus i)")
        ax.plot(x, 10 * np.log10(sp["drop"] + 1e-12), label="drop (bus ii)")
        ax.set(
            title=f"Zhu {dev} predicted, Q0 {q0 / 1e6:g} M",
            xlabel="offset from the pump (GHz)",
            ylabel="transmission (dB)",
            ylim=(-40, 1),
            xlim=(-30, 30),
        )
        ax.legend()
    fig.tight_layout()
    written.append(out / "zhu_spectra.png")
    fig.savefig(written[-1], dpi=120)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for ax, dev, j in zip(
        axes, ("dev1", "dev2"), (1.642, 0.964), strict=True
    ):  # simulated J/2pi at the published reference spacing (FEM, 750 nm)
        wls = simulate.wavelengths(0.2, 1201)
        sp = simulate.spectrum(
            torres_model, simulate.torres_settings(dev, j, q0), wls, "in", ["thru", "drop"]
        )
        x = simulate.to_ghz(wls)
        ax.plot(x, 10 * np.log10(sp["thru"] + 1e-12), label="common bus")
        ax.plot(x, 10 * np.log10(sp["drop"] + 1e-12), label="top bus")
        ax.set(
            title=f"Torres {dev} predicted, Q0 {q0 / 1e6:g} M",
            xlabel="offset from the pump (GHz)",
            ylabel="transmission (dB)",
            ylim=(-40, 1),
        )
        ax.legend()
    fig.tight_layout()
    written.append(out / "torres_spectra.png")
    fig.savefig(written[-1], dpi=120)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(6, 4))
    for q in inputs.Q0_SWEEP:
        r = simulate.ring_spectrum(
            inputs.ZHU["dev2"]["nr"]["radius"],
            inputs.ZHU["dev2"]["nr"]["ng"],
            q,
            simulate.point_qe(0.8),
        )
        ax.plot(
            simulate.to_ghz(r["wls"]), 10 * np.log10(r["thru"] + 1e-12), label=f"Q0 {q / 1e6:g} M"
        )
    ax.set(
        title="Test ring (point coupler, weak coupling) predicted",
        xlabel="offset from the pump (GHz)",
        ylabel="transmission (dB)",
    )
    ax.legend()
    fig.tight_layout()
    written.append(out / "test_ring_spectra.png")
    fig.savefig(written[-1], dpi=120)
    plt.close(fig)
    return written


def main(dies=DIES) -> list[dict]:
    results = [run_die(n) for n in dies if (DESIGNS / f"{n}.manifest.json").exists()]
    plot_examples()
    for r in results:
        print(r["die"], r["points"], "sweep points x Q0,", r["paths"], "facet paths")
    return results


if __name__ == "__main__":
    main()
