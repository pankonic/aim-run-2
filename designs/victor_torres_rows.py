"""Capacity study of the Torres rows (both devices, two buses each): the ring-to-ring spacing is swept along the row.

Run: `uv run python designs/victor_torres_rows.py`. Every other parameter is the published one (designs/victor_torres.py); the sweep is
centred so that it contains the published 450 nm ring-ring gap and no point is below the smallest allowed gap. Writes row GDS files,
`out/designs/rows_victor_torres.json` and prints the table.
"""

import json
from pathlib import Path

from designs import sweeps, victor_torres
from designs.rows import TORRES_DUAL, TORRES_SINGLE, study
from layout.victor_torres import create_victor_torres_device

OUT = Path(__file__).resolve().parents[1] / "out" / "designs"
FAMILY = TORRES_DUAL
FAMILIES = {"dev1": TORRES_DUAL, "dev2": TORRES_DUAL, "dev1_ref": TORRES_SINGLE}


def make_device(device: str, ring_gap: float):
    kw = victor_torres.parameters(device)
    kw.update({"couplers": False, "gap_ring_ring": ring_gap})
    return create_victor_torres_device(**kw)


def gaps_for(n: int) -> list[float]:
    return sweeps.window(victor_torres.SWEEP_REFERENCE, victor_torres.SWEEP_STEP, n)


def main(out: Path = OUT) -> list[dict]:
    from aim_run2_pdk import activate_pdk

    activate_pdk()
    records = []
    for device, family in FAMILIES.items():
        records += study(
            f"torres_{device}", family, lambda g, d=device: make_device(d, g), gaps_for, out
        )
    (out / "rows_victor_torres.json").write_text(json.dumps(records, indent=1), encoding="utf8")
    for r in records:
        print(
            r["family"],
            r["n"],
            "ok" if r["ok"] else "FAILED " + r.get("reason", ""),
            r.get("height_um"),
            r.get("longest_route_um"),
        )
    return records


if __name__ == "__main__":
    main()
