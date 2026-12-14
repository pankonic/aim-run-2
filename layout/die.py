"""Dies: blocks (device rows) stacked from the bottom, every facet slot on one grid (the die's facet pitch), labels and manifests.

A block is built in its own frame, with its slots on the grid, and moved up by a multiple of the slot pitch. Rows are numbered from the
bottom, columns A, B, ... from the left; test rows carry the prefix T. Each die is a list of rows (family, devices) from its design file.
(`dies/victor_torres.py`, `dies/zhu.py`). Works with any PDK: families and the frame are given by the caller.
"""

import csv
import itertools
import json
import math
import string
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import gdsfactory as gf
import klayout.db as kdb

from layout import defaults, sweeps
from layout.constraints import get_constraints
from layout.gds_io import write_gds
from layout.layers import layer_pair, levels
from layout.rows import (
    DIE_HEIGHT,
    DIE_WIDTH,
    SLOT_PITCH,
    VALUES,
    RowFamily,
    build_row,
    label_kwargs,
    routes,
)

END_MARGIN = VALUES[
    "end_margin"
]  # end margin of the facet slots at the top and the bottom of the die (um)
BLOCK_SEPARATION = VALUES["block_separation"]  # free vertical distance between two blocks (um)
ONE_PITCH = 1  # one slot pitch, as a count of pitches
ROUND_SLACK = 1e-9  # floating-point slack when rounding up to a slot line
HEIGHT_SLACK = (
    1e-6  # floating-point slack when comparing the total of the blocks with the die limit (um)
)
DIGITS = 3  # manifest positions are written to the nanometre
TEXT_PART_MAX = defaults.EDGE_COUPLER[
    "text_piece_max"
]  # largest size of one printed character (um); larger pieces are waveguide parts
PROBE_KEEPOUT = VALUES["probe_keepout"]  # free distance around every probe pad (um)

_IDS = itertools.count()  # makes every block cell name unique within one process
FAMILIES: dict[
    str, tuple
] = {}  # family name -> (RowFamily, make_device(device, ring_gap), device, gaps_for(n)); filled by register_family


def register_family(name: str, row_family: RowFamily, make_device, device: str, gaps_for) -> None:
    """Make a device family available to the rows of a die: `make_device(device, ring_gap)` builds one body without facet couplers,
    `gaps_for(n)` gives the ring-ring gaps of a row of `n`."""
    FAMILIES[name] = (row_family, make_device, device, gaps_for)


@dataclass(frozen=True)
class Frame:
    """The chip frame of a platform: how it is added to a die and how the written file is checked (`check(path, tips)`).
    A die built without a frame has none; the platform's die scripts give theirs."""

    add: Callable[[gf.Component], None]
    check: Callable[[str, int | None], dict]


@dataclass
class Block:
    """One row of the die: its component (own frame, slots on the grid), facet records and the numbers reported per block."""

    kind: str
    family: str
    count: int
    component: gf.Component
    records: list[dict]
    y_min: float
    y_max: float
    slots_per_side: int
    longest_route_um: float
    detail: dict = field(default_factory=dict)


def _boxes(row_devices) -> list[tuple[float, float, float, float]]:
    return [(d.x_left, d.y_bottom, d.x_right, d.y_top) for d in row_devices]


def _crossings(device) -> dict[str, int]:
    """Lead crossings of each bus of a device, from its metadata."""
    out: dict[str, int] = {}
    for x in device.info.get("crossings", []):
        out[x["bus"]] = out.get(x["bus"], 0) + 1
    return out


def printed_parts(label: str, pitch: float = SLOT_PITCH) -> int:
    """Separate pieces of the printed polygon text of one label (a character can have several) at a facet pitch."""
    text = gf.components.text_rectangular(
        text=label,
        size=label_kwargs(pitch).get("text_pixel", defaults.EDGE_COUPLER["text_pixel"]),
        layer="WG",
    )
    layer = text.kcl.layer(*layer_pair("WG"))
    return kdb.Region(text.kdb_cell.begin_shapes_rec(layer)).merged().count()


def column(k: int) -> str:
    """Column letters A, B, ..., Z, AA, ..."""
    out, k = "", k + 1
    while k:
        k, r = divmod(k - 1, len(string.ascii_uppercase))
        out = string.ascii_uppercase[r] + out
    return out


def _bus(port: str) -> str:
    tail = port.split("_")[-1]
    return "" if tail == "s" else tail


def dual_block(
    family: str,
    n: int,
    row: str,
    bundle: bool = False,
    pitch: float = SLOT_PITCH,
    label_layer: str | None = "LABEL",
    row_gap: float | None = None,
    route_radius: float | None = None,
    route_stub: float | None = None,
    edge_taper: float | None = None,
) -> Block:
    """A row of `n` devices of one family; labels are row, column and bus (for example 3Bii). `row_gap` (a bus gap shared by the row)
    is given to the family's `make_device` as a third argument; `route_radius` and `route_stub` override the shared route settings."""
    fam, maker, device, gaps_for = FAMILIES[family]
    gaps = gaps_for(n)
    devices = [maker(device, g) if row_gap is None else maker(device, g, row_gap) for g in gaps]
    c, records, boxes = build_row(
        devices,
        fam,
        None
        if route_radius is None and route_stub is None
        else routes(pitch, route_radius, route_stub),
        None,
        name=f"block_{family}_{n}_{row}_{next(_IDS)}",
        label_of=lambda k, port, side: f"{row}{column(k)}{_bus(port)}",
        on_grid=True,
        bundle=bundle,
        pitch=pitch,
        label_layer=label_layer,
        coupler_length=edge_taper,
    )
    lo, hi = c.dbbox().bottom, c.dbbox().top
    return Block(
        "dual",
        family,
        n,
        c,
        records,
        lo,
        hi,
        fam.ports * n,
        max(r["length_um"] for r in records),
        {
            "ring_ring_um": gaps,
            "row_gap_um": row_gap,
            "row": row,
            "boxes": _boxes(boxes),
            "crossings": [_crossings(d) for d in devices],
        },
    )


SIMPLIFY = VALUES[
    "simplify"
]  # tolerance (um) of the simplified outlines used for the clearance tests between blocks; the clearances include it


def _regions(component: gf.Component) -> tuple[kdb.Region, kdb.Region]:
    """Simplified regions of a block: waveguide level, and metal (heater, via, pad line, opening), in database units.

    Outlines are smoothed by `SIMPLIFY` (curves of thousands of points become a few hundred), which is far below the clearances tested.
    """
    lv = levels()
    kcl = component.kcl
    tolerance = round(SIMPLIFY / kcl.dbu)

    def collect(keys):
        out = kdb.Region()
        for key in keys:
            out.insert(component.kdb_cell.begin_shapes_rec(kcl.layer(*lv[key])))
        return out.merged().smoothed(tolerance, True)

    return collect(("wg",)), collect(("heater", "via", "line", "opening"))


def _free_at(
    shift_dbu: int, wg: kdb.Region, metal_keep: kdb.Region, metal: kdb.Region, placed: dict
) -> bool:
    """True when a block moved up by `shift_dbu` keeps its distances to everything placed so far (`metal_keep` is `metal` grown by the probe distance)."""
    w, mk, m = wg.moved(0, shift_dbu), metal_keep.moved(0, shift_dbu), metal.moved(0, shift_dbu)
    return (
        (placed["wg_sized"] & w).is_empty()
        and (placed["metal_keep"] & w).is_empty()
        and (mk & placed["wg"]).is_empty()
        and (placed["metal_sized"] & m).is_empty()
    )


def _place_lowest(b: Block, placed: dict, floor_y: float, dbu: float, pitch: float) -> int:
    """Smallest number of slot pitches the block can move up to (from `floor_y`) so that it is free of everything placed: a bisection
    between the floor and a position above everything, then a step down while the next lower position is still free."""
    wg, metal = _regions(b.component)
    metal_keep = metal.sized(placed["keep_dbu"])
    pitch_dbu = round(pitch / dbu)
    lowest = math.ceil((floor_y - b.y_min) / pitch - ROUND_SLACK)
    lo = lowest
    hi = max(lo, math.ceil((placed["top"] + BLOCK_SEPARATION - b.y_min) / pitch))
    while lo < hi:
        mid = (lo + hi) // 2
        if _free_at(mid * pitch_dbu, wg, metal_keep, metal, placed):
            hi = mid
        else:
            lo = mid + 1
    while lo > lowest and _free_at(pitch_dbu * (lo - ONE_PITCH), wg, metal_keep, metal, placed):
        lo -= ONE_PITCH
    return lo


def stack(
    blocks: list[Block], name: str, pitch: float = SLOT_PITCH
) -> tuple[gf.Component, list[dict]]:
    """Stack blocks from the bottom: each is moved up by whole slot pitches to the lowest position where its waveguides and pads keep their
    distances to everything already placed (so a block can sit beside the slot window of the one below); returns the die and the shifted
    facet records."""
    dbu = gf.kcl.dbu
    placed = {
        "wg": kdb.Region(),
        "wg_sized": kdb.Region(),
        "metal_keep": kdb.Region(),
        "metal_sized": kdb.Region(),
        "keep_dbu": round(PROBE_KEEPOUT / dbu) + round(SIMPLIFY / dbu),
        "top": END_MARGIN,
    }
    done = []
    for b in blocks:
        lines_up = _place_lowest(b, placed, END_MARGIN, dbu, pitch)
        shift = lines_up * pitch
        b.detail["shift"] = shift
        b.detail["y_range"] = (b.y_min + shift, b.y_max + shift)
        b.detail["boxes_die"] = [
            (x0, y0 + shift, x1, y1 + shift) for x0, y0, x1, y1 in b.detail.get("boxes", [])
        ]
        wg, metal = _regions(b.component)
        wg, metal = wg.moved(0, round(shift / dbu)), metal.moved(0, round(shift / dbu))
        placed["wg"] += wg
        margin = round(SIMPLIFY / dbu)
        placed["wg_sized"] += wg.sized(round(BLOCK_SEPARATION / dbu) + margin)
        placed["metal_keep"] += metal.sized(round(PROBE_KEEPOUT / dbu) + margin)
        placed["metal_sized"] += metal.sized(round(BLOCK_SEPARATION / dbu) + margin)
        placed["top"] = max(placed["top"], b.y_max + shift)
        done.append(b)
    top = max(b.y_max + b.detail["shift"] for b in done)
    if top > DIE_HEIGHT - END_MARGIN + HEIGHT_SLACK:
        raise ValueError(
            f"the blocks need {top:.0f} um of height, the die allows {DIE_HEIGHT - END_MARGIN:.0f} um"
        )
    die = gf.Component(
        name
    )  # created after the height check, so a failed attempt leaves no cell of this name
    for b in done:
        (die << b.component).dmove((0, b.detail["shift"]))
    records = []
    for b in done:
        for r in b.records:
            records.append(
                {
                    **{k: v for k, v in r.items() if k not in ("route", "waypoints")},
                    "slot_y_die": (r["slot_y"] if r["side"] == "left" else -r["slot_y"])
                    + b.detail["shift"],
                    "block": b.detail["row"],
                    "family": b.family,
                }
            )
    return die, records


BEND_REASONS = {
    "U": "the slot lies below the lane (the lane has to clear the device bodies), so the route descends near the facet: four bends",
    "S": "nearest device: the facet slot is at least two bend radii away from the port, so the route is an S: two bends",
}


def bend_summary(records: list[dict]) -> dict:
    """Bends per routed bus: maximum, mean, and the routes with more than two bends with the reason."""
    routed = [r for r in records if r.get("kind") in ("S", "L", "U")]
    bends = [r["bends"] for r in routed]
    return {
        "routes": len(routed),
        "max": max(bends),
        "mean": round(sum(bends) / len(bends), 2),
        "zero": sum(1 for b in bends if b == 0),
        "two_or_fewer": sum(1 for b in bends if b <= 2),
        "more_than_two": [
            {
                "label": r["label"],
                "side": r["side"],
                "bends": r["bends"],
                "reason": BEND_REASONS[r["kind"]],
            }
            for r in routed
            if r["bends"] > 2
        ],
    }


def pitch_of(block: Block, order: list[Block]) -> float:
    """Vertical distance from this block to the next one placed above it (the row pitch); 0 for the last block."""
    i = order.index(block)
    return order[i + 1].detail["shift"] - block.detail["shift"] if i + 1 < len(order) else 0.0


def skipped_slots(records: list[dict], pitch: float = SLOT_PITCH) -> dict:
    """Unused slot positions between the lowest and the highest coupler of each facet (grid positions without a coupler)."""
    out = {}
    for side in ("left", "right"):
        ys = sorted(r["slot_y_die"] for r in records if r["side"] == side)
        out[side] = round((ys[-1] - ys[0]) / pitch) + 1 - len(ys)
    return out


def _iter(rsi):
    while not rsi.at_end():
        yield rsi
        rsi.next()


def readback(
    die: gf.Component,
    path: str,
    parts_expected: int,
    boxes: list | None = None,
    frame: Frame | None = None,
    tips: int | None = None,
) -> dict:
    """Write the die, read it back: waveguide parts, minimum-space violations, pad keep-out violations, labels."""
    write_gds(die, path)
    ly = kdb.Layout()
    ly.read(path)
    top = ly.top_cell()
    lv = levels()
    wg_all = kdb.Region(top.begin_shapes_rec(ly.layer(*lv["wg"]))).merged()
    text = kdb.Region()
    wg = kdb.Region()
    for part in (
        wg_all.each()
    ):  # printed label characters are small, separate pieces on the waveguide level
        box = part.bbox()
        small = box.width() * ly.dbu <= TEXT_PART_MAX and box.height() * ly.dbu <= TEXT_PART_MAX
        (text if small else wg).insert(part)
    pads = kdb.Region(top.begin_shapes_rec(ly.layer(*lv["line"]))).merged()
    dbu = ly.dbu
    space = wg.space_check(round(get_constraints().wg_min_space / dbu)).count()
    hits = pads.sized(round(PROBE_KEEPOUT / dbu)) & wg
    inside = [
        kdb.Box(round(x0 / dbu), round(y0 / dbu), round(x1 / dbu), round(y1 / dbu))
        for x0, y0, x1, y1 in boxes or []
    ]
    probe = sum(
        True for p in hits.each() if not any(b.contains(p.bbox().center()) for b in inside)
    )  # a pad next to its own device's bus is part of the device
    labels = sorted(
        it.shape().text_string
        for it in _iter(top.begin_shapes_rec(ly.layer(*lv["label"])))
        if it.shape().is_text()
    )
    frame_result = frame.check(path, tips) if frame else None
    bb = top.dbbox()
    content = (
        frame_result["content_bbox_um"] if frame_result else [bb.left, bb.bottom, bb.right, bb.top]
    )
    return {
        "parts": wg.count(),
        "text_parts": text.count(),
        "frame": frame_result,
        "parts_expected": parts_expected,
        "space_violations": space,
        "probe_keepout_violations": probe,
        "labels": labels,
        "bbox_um": content,
    }


def _label_layer(variant: dict) -> str | None:
    """Layer of the text records at the couplers; None (`variant["label_records"]` False) leaves only the printed polygon text."""
    return "LABEL" if variant.get("label_records", True) else None


def build_die(name: str, variant: dict, out_dir: Path, frame: Frame | None = None) -> dict:
    """Build, stack, read back and write one die; returns the report (placed devices per family, slots, heights, checks).

    `variant["rows"]` lists the device rows bottom to top as (family, devices) or (family, devices, row_gap);
    `variant["route_radius"]`, `variant["route_stub"]` and `variant["edge_taper"]` (length of the facet coupler taper) override the shared settings; `variant["pitch"]` is the facet pitch (default `SLOT_PITCH`) and `variant["routed"]`
    selects the bundle routing (nearest device straight, every other route two bends). `frame` is added to the die and checked on the
    written file; without it the die has none. A die whose rows do not fit raises ValueError.
    """
    pitch = variant.get("pitch", SLOT_PITCH)
    duals = [
        dual_block(
            family,
            spec[0],
            str(i + 1),
            variant.get("routed", False),
            pitch,
            _label_layer(variant),
            row_gap=(spec[1:] or [None])[0],
            route_radius=variant.get("route_radius"),
            route_stub=variant.get("route_stub"),
            edge_taper=variant.get("edge_taper"),
        )
        for i, (family, *spec) in enumerate(variant["rows"])
    ]
    die, records = stack(duals, name, pitch)
    parts = sum(b.count * FAMILIES[b.family][0].parts for b in duals)
    if frame:
        frame.add(die)
    slots = sum(b.slots_per_side for b in duals)
    check = readback(
        die,
        str(out_dir / f"{name}.gds"),
        parts,
        [bx for b in duals for bx in b.detail.get("boxes_die", [])],
        frame=frame,
        tips=2 * slots,
    )
    if not variant.get(
        "label_records", True
    ):  # no text records in the GDS: the labels are those of the facet records (printed pieces are counted below)
        check["labels"] = sorted(r["label"] for r in records)
    check["text_parts_expected"] = sum(printed_parts(r["label"], pitch) for r in records)
    placed: dict[str, int] = {}
    for b in duals:
        placed[b.family] = placed.get(b.family, 0) + b.count
    report = {
        "name": name,
        "rows": [
            {
                "family": b.family,
                "n": b.count,
                "row": b.detail["row"],
                "y_range_um": [round(v, 1) for v in b.detail["y_range"]],
                "slots_per_side": b.slots_per_side,
                "longest_route_um": round(b.longest_route_um),
                "pitch_um": round(pitch_of(b, duals), 1),
            }
            for b in duals
        ],
        "placed_per_family": placed,
        "skipped_slots": skipped_slots(records, pitch),
        "pitch_um": pitch,
        "bends": bend_summary(records),
        "slots_per_side": sum(b.slots_per_side for b in duals),
        "check": {k: v for k, v in check.items() if k != "labels"},
        "labels": check["labels"],
    }
    write_manifest(out_dir, name, duals, records, report)
    return report


def write_manifest(
    out_dir: Path, name: str, blocks: list[Block], records: list[dict], report: dict
) -> None:
    """One row per facet coupler: label, side, position, family, device, ring-ring spacing and predicted coupling (ignored out/ files)."""
    by_row = {(b.kind, b.detail["row"]): b for b in blocks}
    rows = []
    for r in records:
        block = next(b for b in blocks if b.detail["row"] == r["block"] and b.family == r["family"])
        entry = {
            "label": r["label"],
            "side": r["side"],
            "x_um": 0.0 if r["side"] == "left" else DIE_WIDTH,
            "y_um": round(r["slot_y_die"], DIGITS),
            "row": r["block"],
            "family": r["family"],
            "port": r["port"],
            "device_index": r["device"],
        }
        if block.kind == "dual":
            gap = block.detail["ring_ring_um"][r["device"]]
            table = r["family"]
            entry["route_length_um"] = r.get("length_um", 0.0)
            entry["bends"] = r.get("bends", 0)
            entry["crossings_on_bus"] = block.detail["crossings"][r["device"]].get(
                _bus(r["port"]), 0
            )
            entry["ring_ring_um"] = gap
            entry["row_gap_um"] = block.detail["row_gap_um"]
            entry["predicted_j_over_2pi_ghz"] = sweeps.predicted_j(table, gap)
        rows.append(entry)
    rows.sort(key=lambda e: (e["side"], e["y_um"]))
    (out_dir / f"{name}.manifest.json").write_text(
        json.dumps(
            {
                "die": name,
                "report": {k: v for k, v in report.items() if k != "labels"},
                "couplers": rows,
            },
            indent=1,
        ),
        encoding="utf8",
    )
    with (out_dir / f"{name}.manifest.csv").open("w", newline="", encoding="utf8") as fh:
        writer = csv.DictWriter(fh, fieldnames=sorted({k for e in rows for k in e}))
        writer.writeheader()
        writer.writerows(rows)
    del by_row
