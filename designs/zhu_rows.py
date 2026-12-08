"""Capacity study of the Zhu rows: Device 2 and Device 3, the ring-ring gap swept along the row.

Run: `uv run python designs/zhu_rows.py`. Every other parameter is the one of designs/zhu.py; the sweep starts at the smallest allowed gap
of the active PDK. Writes row GDS files and `out/designs/rows_zhu.json` and prints the table.
"""

import json
from pathlib import Path

from designs import sweeps, zhu
from designs.rows import RowFamily, study
from layout.zhu import create_zhu_device

OUT = Path(__file__).resolve().parents[1] / "out" / "designs"
FAMILY = RowFamily(
    top="i", bottom="ii", parts=4
)  # bus i on top; two buses and two rings per device


def make_device(device: str, ring_gap: float):
    kw = zhu.parameters(device)
    kw.update({"couplers": False, "gap_rc_nr": ring_gap})
    return create_zhu_device(**kw)


def gaps_for(n: int) -> list[float]:
    return sweeps.from_floor(zhu.SWEEP_STEP, n)


def main(out: Path = OUT) -> list[dict]:
    from aim_run2_pdk import activate_pdk

    activate_pdk()
    records = []
    for device in ("dev2", "dev3"):
        records += study(
            f"zhu_{device}", FAMILY, lambda g, d=device: make_device(d, g), gaps_for, out
        )
    (out / "rows_zhu.json").write_text(json.dumps(records, indent=1), encoding="utf8")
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
