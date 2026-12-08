"""Verification of the four dies: official deck, polygon checks, manifest against GDS, checksums, tool versions.

Run: `uv run python designs/verify_dies.py`. Writes `out/designs/verification.json` (ignored). The foundry export macro is not run.
"""

import hashlib
import json
import subprocess
from pathlib import Path

import klayout.db as kdb

from aim_run2_pdk import activate_pdk
from aim_run2_pdk.config import load_config
from aim_run2_pdk.drc import category_count, deck_path, run_deck
from designs.die import _iter
from layout.layers import levels

OUT = Path(__file__).resolve().parents[1] / "out" / "designs"
DIES = ("ZHU", "VICTOR_TORRES", "AIM_RUN_2_V1", "AIM_RUN_2_V2")
RECOMMENDED_MARKER = (
    "GF919cr"  # reported by the official deck for gaps below the recommended spacing
)


def labels_of(gds: Path) -> list[str]:
    ly = kdb.Layout()
    ly.read(str(gds))
    top = ly.top_cell()
    return sorted(
        it.shape().text_string
        for it in _iter(top.begin_shapes_rec(ly.layer(*levels()["label"])))
        if it.shape().is_text()
    )


def verify(name: str, cfg: dict, out: Path = OUT) -> dict:
    gds = out / f"{name}.gds"
    report = out / f"{name}.lyrdb"
    markers = run_deck(gds, report, cfg["AIM_PDK_ROOT"], cfg["KLAYOUT_EXE"])
    manifest = json.loads((out / f"{name}.manifest.json").read_text(encoding="utf8"))["couplers"]
    gds_labels = labels_of(gds)
    manifest_labels = sorted(m["label"] for m in manifest)
    per_side = {s: [m["label"] for m in manifest if m["side"] == s] for s in ("left", "right")}
    return {
        "die": name,
        "sha256": hashlib.sha256(gds.read_bytes()).hexdigest(),
        "bytes": gds.stat().st_size,
        "deck_categories": category_count(report),
        "deck_markers": markers,
        "recommended_space_markers": markers.get(RECOMMENDED_MARKER, 0),
        "other_markers": {k: v for k, v in markers.items() if k != RECOMMENDED_MARKER},
        "labels_in_gds": len(gds_labels),
        "labels_in_manifest": len(manifest_labels),
        "labels_agree": gds_labels == manifest_labels,
        "labels_unique_per_side": all(len(v) == len(set(v)) for v in per_side.values()),
        "couplers_per_side": {s: len(v) for s, v in per_side.items()},
    }


def main(out: Path = OUT) -> list[dict]:
    activate_pdk()
    cfg = load_config()
    versions = {
        "klayout": subprocess.run(
            [str(cfg["KLAYOUT_EXE"]), "-v"], capture_output=True, text=True, check=False
        ).stdout.strip(),
        "deck": str(deck_path(cfg["AIM_PDK_ROOT"]).name),
    }
    results = [verify(name, cfg, out) for name in DIES]
    (out / "verification.json").write_text(
        json.dumps({"versions": versions, "dies": results}, indent=1), encoding="utf8"
    )
    for r in results:
        print(
            r["die"],
            "categories",
            r["deck_categories"],
            "markers",
            r["deck_markers"],
            "labels agree",
            r["labels_agree"],
            r["sha256"][:12],
        )
    return results


if __name__ == "__main__":
    main()
