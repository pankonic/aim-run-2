"""Dies: blocks (device rows, test lines, test rings) stacked from the bottom, every facet slot on one grid (the die's facet pitch), labels and manifests.

A block is built in its own frame, with its slots on the grid, and moved up by a multiple of the slot pitch. Rows are numbered from the
bottom, columns A, B, ... from the left; test rows carry the prefix T. Each die is a list of rows (family, devices) from its design file.
(`designs/victor_torres.py`, `designs/zhu.py`).
"""

import csv
import itertools
import json
import math
from dataclasses import dataclass, field
from pathlib import Path

import gdsfactory as gf
import klayout.db as kdb

from aim_run2_pdk.config import load_config
from aim_run2_pdk.frame import add_frame, check_frame
from designs import sweeps, test_band, victor_torres, zhu
from designs.common import write_gds
from designs.rows import (
    DIE_HEIGHT,
    DIE_WIDTH,
    RING_SINGLE,
    SLOT_PITCH,
    TORRES_DUAL,
    TORRES_SINGLE,
    ZHU_DUAL,
    build_row,
    label_kwargs,
)
from layout import defaults
from layout.constraints import get_constraints
from layout.couplers import edge_coupler
from layout.layers import layer_pair, levels

END_MARGIN = (
    200.0  # owner value: end margin of the facet slots at the top and the bottom of the die (um); raised from 100 because the bottom row sat too close to the die edge
)
BLOCK_SEPARATION = 10.0  # assumed value: free vertical distance between two blocks (um)
ONE_PITCH = 1  # one slot pitch, as a count of pitches
ROUND_SLACK = 1e-9  # floating-point slack when rounding up to a slot line
TEXT_PART_MAX = 40.0  # assumed value: largest size of one printed character (um); larger pieces are waveguide parts
PROBE_KEEPOUT = 30.0  # assumed value: free distance around every probe pad (um)

_IDS = itertools.count()  # makes every block cell name unique within one process
FAMILIES = {
    "torres_dev1": (
        TORRES_DUAL,
        victor_torres.make_device,
        "dev1",
        victor_torres.gaps_for,
    ),
    "torres_dev2": (
        TORRES_DUAL,
        victor_torres.make_device,
        "dev2",
        victor_torres.gaps_for,
    ),
    "torres_dev1_ref": (
        TORRES_SINGLE,
        victor_torres.make_device,
        "dev1_ref",
        victor_torres.gaps_for,
    ),
    "zhu_dev2": (ZHU_DUAL, zhu.make_device, "dev2", zhu.gaps_for),
    "zhu_dev3": (ZHU_DUAL, zhu.make_device, "dev3", lambda n: zhu.gaps_for(n, "dev3")),
}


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
        k, r = divmod(k - 1, 26)
        out = chr(65 + r) + out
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
) -> Block:
    """A row of `n` devices of one family; labels are row, column and bus (for example 3Bii)."""
    fam, maker, device, gaps_for = FAMILIES[family]
    gaps = gaps_for(n)
    devices = [maker(device, g) for g in gaps]
    c, records, boxes = build_row(
        devices,
        fam,
        None,
        None,
        name=f"block_{family}_{n}_{row}_{next(_IDS)}",
        label_of=lambda k, port, side: f"{row}{column(k)}{_bus(port)}",
        on_grid=True,
        bundle=bundle,
        pitch=pitch,
        label_layer=label_layer,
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
            "row": row,
            "boxes": _boxes(boxes),
            "crossings": [_crossings(d) for d in devices],
        },
    )


def rings_block(
    specs: list[tuple[str, dict]],
    row: str,
    bundle: bool = False,
    pitch: float = SLOT_PITCH,
    label_layer: str | None = "LABEL",
) -> Block:
    """A row of single-bus test rings (labels T<row><column>)."""
    devices = [test_band.ring_structure(**kw) for _, kw in specs]
    c, records, boxes = build_row(
        devices,
        RING_SINGLE,
        None,
        None,
        name=f"block_rings_{row}_{next(_IDS)}",
        label_of=lambda k, port, side: f"T{row}{column(k)}",
        on_grid=True,
        bundle=bundle,
        pitch=pitch,
        label_layer=label_layer,
    )
    lo, hi = c.dbbox().bottom, c.dbbox().top
    return Block(
        "rings",
        "test_rings",
        len(specs),
        c,
        records,
        lo,
        hi,
        len(specs),
        max(r["length_um"] for r in records),
        {"structures": [n for n, _ in specs], "row": row, "boxes": _boxes(boxes)},
    )


def lines_block(
    lines: list[dict], row: str, pitch: float = SLOT_PITCH, label_layer: str | None = "LABEL"
) -> Block:
    """Test lines from the left to the right facet: one slot per side for each line."""
    body, recs = test_band.lines_component(lines, pitch)
    c = gf.Component(f"block_lines_{row}_{next(_IDS)}")
    c << body
    tip_edge = edge_coupler("WG", side="left")
    records = []
    for k, rec in enumerate(recs):
        label = f"T{row}{column(k)}"
        for side, y in (("left", rec["y_left"]), ("right", rec["y_right"])):
            ec = c << edge_coupler(
                "WG",
                bus_width=test_band.BUS_WIDTH,
                side=side,
                label=label,
                label_layer=label_layer,
                **label_kwargs(pitch),
            )
            ec.dmove((0 if side == "left" else DIE_WIDTH, y))
            records.append(
                {
                    "side": side,
                    "label": label,
                    "slot_y": y,
                    "device": k,
                    "port": rec["name"],
                    "length_um": 0.0,
                    "bends": 0,
                    "kind": rec["kind"],
                }
            )
    del tip_edge
    bb = c.dbbox()
    return Block(
        "lines",
        "test_lines",
        len(lines),
        c,
        records,
        bb.bottom,
        bb.top,
        len(lines),
        0.0,
        {
            "lines": [r["name"] for r in recs],
            "row": row,
            "boxes": [(0.0, bb.bottom, DIE_WIDTH, bb.top)],
        },  # metal strips of the crossing lines are not pads,
    )


SIMPLIFY = 1.0  # assumed value: tolerance (um) of the simplified outlines used for the clearance tests between blocks; the clearances include it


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
    if top > DIE_HEIGHT - END_MARGIN + 1e-6:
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
                    "slot_y_die": r["slot_y"] + b.detail["shift"]
                    if b.kind == "lines"
                    else (r["slot_y"] if r["side"] == "left" else -r["slot_y"]) + b.detail["shift"],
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
    pdk_root: str | None = None,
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
    frame_result = check_frame(path, pdk_root, expected_tips=tips) if pdk_root else None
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


def test_blocks(variant: dict) -> list[Block]:
    """Test rows, bottom to top: the ring row and the lines; or two straight-throughs for the development dies."""
    blocks = []
    pitch = variant.get("pitch", SLOT_PITCH)
    layer = _label_layer(variant)
    if variant["test"] == "band":
        rows = test_band.ring_rows()
        blocks += [
            rings_block(specs, str(i + 1), variant.get("routed", False), pitch, layer)
            for i, specs in enumerate(rows)
        ]
        blocks.append(lines_block(test_band.line_blocks_spec(), str(len(rows) + 1), pitch, layer))
    elif variant["test"] == "lines":
        blocks.append(
            lines_block(
                [
                    {"name": f"straight_{i + 1}", "kind": "straight"}
                    for i in range(variant["lines"])
                ],
                "1",
                pitch,
                layer,
            )
        )
    return blocks


def build_die(name: str, variant: dict, out_dir: Path) -> dict:
    """Build, stack, read back and write one die; returns the report (placed devices per family, slots, heights, checks).

    `variant["rows"]` lists the device rows bottom to top as (family, devices); `variant["test"]` is "band" (test rings and lines),
    "lines" (a few straight-throughs) or None; `variant["pitch"]` is the facet pitch (default `SLOT_PITCH`) and `variant["routed"]`
    selects the bundle routing (nearest device straight, every other route two bends). A die whose rows do not fit raises ValueError.
    """
    pitch = variant.get("pitch", SLOT_PITCH)
    tests = test_blocks(variant)
    duals = [
        dual_block(family, n, str(i + 1), variant.get("routed", False), pitch, _label_layer(variant))
        for i, (family, n) in enumerate(variant["rows"])
    ]
    die, records = stack(duals + tests, name, pitch)
    parts = sum(b.count * FAMILIES[b.family][0].parts for b in duals)
    parts += sum(b.count * (2 if b.kind == "rings" else 1) for b in tests)
    pdk_root = load_config()["AIM_PDK_ROOT"]
    add_frame(die, pdk_root)
    slots = sum(b.slots_per_side for b in duals + tests)
    check = readback(
        die,
        str(out_dir / f"{name}.gds"),
        parts,
        [bx for b in duals + tests for bx in b.detail.get("boxes_die", [])],
        pdk_root=pdk_root,
        tips=2 * slots,
    )
    if not variant.get("label_records", True):  # no text records in the GDS: the labels are those of the facet records (printed pieces are counted below)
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
                "pitch_um": round(pitch_of(b, duals + tests), 1),
            }
            for b in duals
        ],
        "test_rows": [
            {
                "kind": b.kind,
                "count": b.count,
                "row": b.detail["row"],
                "y_range_um": [round(v, 1) for v in b.detail["y_range"]],
                "slots_per_side": b.slots_per_side,
            }
            for b in tests
        ],
        "placed_per_family": placed,
        "skipped_slots": skipped_slots(records, pitch),
        "pitch_um": pitch,
        "bends": bend_summary(records),
        "slots_per_side": sum(b.slots_per_side for b in duals + tests),
        "check": {k: v for k, v in check.items() if k != "labels"},
        "labels": check["labels"],
    }
    write_manifest(out_dir, name, duals + tests, records, report)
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
            "y_um": round(r["slot_y_die"], 3),
            "row": r["block"],
            "family": r["family"],
            "port": r["port"],
            "device_index": r["device"],
        }
        if block.kind == "dual":
            gap = block.detail["ring_ring_um"][r["device"]]
            fam_key = r["family"]
            table = "torres_" + fam_key.split("_")[1] if fam_key.startswith("torres") else fam_key
            entry["route_length_um"] = r.get("length_um", 0.0)
            entry["bends"] = r.get("bends", 0)
            entry["crossings_on_bus"] = block.detail["crossings"][r["device"]].get(
                _bus(r["port"]), 0
            )
            entry["ring_ring_um"] = gap
            entry["predicted_j_over_2pi_ghz"] = sweeps.predicted_j(table.replace("_ref", ""), gap)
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
