"""Manifest of a built device (shared by the design scripts): one row per facet port, in JSON and CSV next to the GDS.

Every row carries the label text, side, bus, port name, position, device name, family and variant, the bus role, the coupled rings,
the geometry hash, and the full parameter set with the label of each value (published, simulated, owner, assumed, placeholder).
Label prefixes are per device for now; a die-level placement would extend them.
"""

import csv
import hashlib
import json
from pathlib import Path

import gdsfactory as gf

from designs.common import split
from layout.layers import levels
from layout.measure import layer_region

COLUMNS = (
    "label", "side", "bus", "port", "port_role", "x_um", "y_um", "device", "family", "variant", "bus_role", "coupled_rings", "geometry_sha256", "parameters",
)  # fmt: skip


def geometry_hash(comp: gf.Component) -> dict[str, str]:
    """sha256 of the merged polygons of each level (sorted, so it does not depend on drawing order)."""
    out = {}
    for key, pair in levels().items():
        polys = sorted(str(p) for p in layer_region(comp, pair).each())
        out[key] = hashlib.sha256("\n".join(polys).encode()).hexdigest()
    return out


def _plain(value):
    return list(value) if isinstance(value, tuple) else value


def write_manifest(
    out_dir: Path,
    stem: str,
    comp: gf.Component,
    *,
    family: str,
    variant: str,
    tables: dict[str, dict],
    coupled: dict[str, list[str]],
) -> tuple[Path, Path]:
    """Write `<stem>.manifest.json` and `.manifest.csv`; `tables` are the (value, label) tables of the design, `coupled` bus -> rings."""
    info = comp.info
    prefix = split(tables["device"]["label_prefix"])[0]
    params = {
        group: {
            k: {"value": _plain(v), "label": lab}
            for k, (v, lab) in ((k, split(e)) for k, e in table.items())
        }
        for group, table in tables.items()
    }
    digest = geometry_hash(comp)
    rows = []
    for port in comp.ports:
        if not port.name.startswith("o_"):
            continue
        _, side, bus = port.name.split("_")
        rows.append(
            {
                "label": f"{prefix}{bus}" if prefix else "",
                "side": side,
                "bus": bus,
                "port": port.name,
                "port_role": dict(info.get("port_roles", {})).get(port.name, ""),
                "x_um": round(float(port.dcenter[0]), 4),
                "y_um": round(float(port.dcenter[1]), 4),
                "device": info["name"],
                "family": family,
                "variant": variant,
                "bus_role": info["bus_roles"][bus],
                "coupled_rings": coupled[bus],
                "geometry_sha256": digest,
                "parameters": params,
            }
        )
    rows.sort(key=lambda r: (r["bus"], r["side"]))
    json_path, csv_path = out_dir / f"{stem}.manifest.json", out_dir / f"{stem}.manifest.csv"
    json_path.write_text(json.dumps({"device": stem, "ports": rows}, indent=1), encoding="utf8")
    with csv_path.open("w", newline="", encoding="utf8") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUMNS)
        writer.writeheader()
        for r in rows:
            writer.writerow(
                {
                    **r,
                    "coupled_rings": ";".join(r["coupled_rings"]),
                    "geometry_sha256": json.dumps(r["geometry_sha256"]),
                    "parameters": json.dumps(r["parameters"]),
                }
            )
    return json_path, csv_path
