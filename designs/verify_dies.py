"""Verification of the three dies: official deck, supplemental frame check, printed labels, manifest against GDS, checksums, tool versions.

Run: `uv run python designs/verify_dies.py`. Writes `out/gds/verification.json` (ignored). The foundry export macro is not run.
"""

import hashlib
import json
import subprocess
from pathlib import Path

import klayout.db as kdb

from aim_run2_pdk import activate_pdk
from aim_run2_pdk.config import load_config
from aim_run2_pdk.drc import category_count, deck_path, run_deck
from aim_run2_pdk.frame import check_frame
from designs.die import _iter, printed_parts
from designs.rows import SLOT_PITCH, VALUES
from layout import defaults
from layout.layers import levels

OUT = Path(__file__).resolve().parents[1] / "out" / "gds"
DIES = ("ZHU", "VICTOR_TORRES")
TEXT_PIECE_MAX = defaults.EDGE_COUPLER["text_piece_max"]  # largest size of one printed character piece (um)
TEXT_ZONE = VALUES["text_zone"]  # how far from the die edge printed label text is looked for (um)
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


def printed_labels(gds: Path, manifest: list[dict], pitch: float) -> dict:
    """Every coupler has its own printed polygon text beside it: the character pieces on the waveguide level lie near the facet inside the
    coupler's own band (from its axis up to the next coupler axis), their number equals that of the label's text, and no piece of another
    label shares the band; the texts are unique per facet (the manifest labels)."""
    ly = kdb.Layout()
    ly.read(str(gds))
    top = ly.top_cell()
    dbu = ly.dbu
    wg = kdb.Region(top.begin_shapes_rec(ly.layer(*levels()["wg"]))).merged()
    pieces = [
        p for p in wg.each() if max(p.bbox().width(), p.bbox().height()) * dbu <= TEXT_PIECE_MAX
    ]
    missing, wrong_count = [], []
    for m in manifest:
        x_edge = m["x_um"]
        near = [
            p
            for p in pieces
            if m["y_um"] <= p.bbox().bottom * dbu
            and p.bbox().top * dbu <= m["y_um"] + pitch
            and 0
            < (
                p.bbox().left * dbu - x_edge
                if m["side"] == "left"
                else x_edge - p.bbox().right * dbu
            )
            <= TEXT_ZONE
        ]
        if not near:
            missing.append(m["label"])
        elif len(near) != printed_parts(m["label"], pitch):
            wrong_count.append(m["label"])
    labels = [m["label"] for m in manifest]
    return {
        "couplers": len(manifest),
        "without_printed_text": missing,
        "wrong_piece_count": wrong_count,
        "unique_per_facet": all(
            len({m["label"] for m in manifest if m["side"] == s})
            == len([m for m in manifest if m["side"] == s])
            for s in ("left", "right")
        ),
        "distinct_labels": len(set(labels)),
    }


def verify(name: str, cfg: dict, out: Path = OUT) -> dict:
    gds = out / f"{name}.gds"
    report = out / f"{name}.lyrdb"
    markers = run_deck(gds, report, cfg["AIM_PDK_ROOT"], cfg["KLAYOUT_EXE"])
    manifest = json.loads((out / f"{name}.manifest.json").read_text(encoding="utf8"))["couplers"]
    gds_labels = labels_of(gds)
    manifest_labels = sorted(m["label"] for m in manifest)
    per_side = {s: [m["label"] for m in manifest if m["side"] == s] for s in ("left", "right")}
    pitch = json.loads((out / f"{name}.manifest.json").read_text(encoding="utf8"))["report"].get(
        "pitch_um", SLOT_PITCH
    )
    printed = printed_labels(gds, manifest, pitch)
    frame = check_frame(gds, cfg["AIM_PDK_ROOT"], expected_tips=len(manifest))
    return {
        "die": name,
        "frame_check": frame,
        "printed_labels": printed,
        "sha256": hashlib.sha256(gds.read_bytes()).hexdigest(),
        "bytes": gds.stat().st_size,
        "deck_categories": category_count(report),
        "deck_markers": markers,
        "recommended_space_markers": markers.get(RECOMMENDED_MARKER, 0),
        "other_markers": {k: v for k, v in markers.items() if k != RECOMMENDED_MARKER},
        "labels_in_gds": len(gds_labels),
        "labels_in_manifest": len(manifest_labels),
        "label_records_in_gds": bool(gds_labels),  # False: a die built without text records (only the printed polygon text carries the labels)
        "labels_agree": (gds_labels == manifest_labels)
        if gds_labels
        else not (printed["without_printed_text"] or printed["wrong_piece_count"]),
        "labels_unique_per_side": all(len(v) == len(set(v)) for v in per_side.values()),
        "couplers_per_side": {s: len(v) for s, v in per_side.items()},
    }


def main(out: Path = OUT, dies=DIES) -> list[dict]:
    activate_pdk()
    cfg = load_config()
    versions = {
        "klayout": subprocess.run(
            [str(cfg["KLAYOUT_EXE"]), "-v"], capture_output=True, text=True, check=False
        ).stdout.strip(),
        "deck": str(deck_path(cfg["AIM_PDK_ROOT"]).name),
    }
    results = [verify(name, cfg, out) for name in dies]
    for r in results:  # one file per die, so the dies can be verified in parallel processes
        (out / f"{r['die']}.verification.json").write_text(json.dumps(r, indent=1), encoding="utf8")
    found = [
        json.loads((out / f"{n}.verification.json").read_text(encoding="utf8"))
        for n in DIES
        if (out / f"{n}.verification.json").exists()
    ]
    (out / "verification.json").write_text(
        json.dumps({"versions": versions, "dies": found}, indent=1), encoding="utf8"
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
    import sys

    main(dies=tuple(sys.argv[1:]) or DIES)
