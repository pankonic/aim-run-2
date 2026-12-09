"""Dies: blocks (device rows, test lines, test rings) stacked from the bottom, every facet slot on one 127 um grid, labels and manifests.

A block is built in its own frame, with its slots on the grid, and moved up by a multiple of the slot pitch. Rows are numbered from the
bottom, columns A, B, ... from the left; test rows carry the prefix T. Heights for planning come from the row studies
(`designs/victor_torres_rows.py`, `designs/zhu_rows.py`).
"""

import csv
import itertools
import json
import math
from dataclasses import dataclass, field
from pathlib import Path

import gdsfactory as gf
import klayout.db as kdb

from designs import sweeps, test_band, victor_torres_rows, zhu_rows
from designs.common import write_gds
from designs.rows import (
    DIE_HEIGHT,
    DIE_WIDTH,
    RING_SINGLE,
    ROUTES,
    SLOT_PITCH,
    TORRES_DUAL,
    TORRES_SINGLE,
    ZHU_DUAL,
    build_row,
)
from layout.constraints import get_constraints
from layout.couplers import edge_coupler
from layout.layers import levels

END_MARGIN = (
    100.0  # owner value: end margin of the facet slots at the top and the bottom of the die (um)
)
BLOCK_SEPARATION = 20.0  # assumed value: free vertical distance between two blocks (um)
ROUND_SLACK = 1e-9  # floating-point slack when rounding up to a slot line
PROBE_KEEPOUT = 30.0  # assumed value: free distance around every probe pad (um)

_IDS = itertools.count()  # makes every block cell name unique within one process
FAMILIES = {
    "torres_dev1": (
        TORRES_DUAL,
        victor_torres_rows.make_device,
        "dev1",
        victor_torres_rows.gaps_for,
    ),
    "torres_dev2": (
        TORRES_DUAL,
        victor_torres_rows.make_device,
        "dev2",
        victor_torres_rows.gaps_for,
    ),
    "torres_dev1_ref": (
        TORRES_SINGLE,
        victor_torres_rows.make_device,
        "dev1_ref",
        victor_torres_rows.gaps_for,
    ),
    "zhu_dev2": (ZHU_DUAL, zhu_rows.make_device, "dev2", zhu_rows.gaps_for),
    "zhu_dev3": (ZHU_DUAL, zhu_rows.make_device, "dev3", lambda n: zhu_rows.gaps_for(n, "dev3")),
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


def dual_block(family: str, n: int, row: str) -> Block:
    """A row of `n` devices of one family; labels are row, column and bus (for example 3Bii)."""
    fam, maker, device, gaps_for = FAMILIES[family]
    gaps = gaps_for(n)
    devices = [maker(device, g) for g in gaps]
    c, records, boxes = build_row(
        devices,
        fam,
        ROUTES,
        None,
        name=f"block_{family}_{n}_{row}_{next(_IDS)}",
        label_of=lambda k, port, side: f"{row}{column(k)}{_bus(port)}",
        on_grid=True,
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


def rings_block(specs: list[tuple[str, dict]], row: str) -> Block:
    """A row of single-bus test rings (labels T<row><column>)."""
    devices = [test_band.ring_structure(**kw) for _, kw in specs]
    c, records, boxes = build_row(
        devices,
        RING_SINGLE,
        ROUTES,
        None,
        name=f"block_rings_{row}_{next(_IDS)}",
        label_of=lambda k, port, side: f"T{row}{column(k)}",
        on_grid=True,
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


def lines_block(lines: list[dict], row: str) -> Block:
    """Test lines from the left to the right facet: one slot per side for each line; a loss meander also reserves the slot rows its teeth reach."""
    body, recs = test_band.lines_component(lines)
    c = gf.Component(f"block_lines_{row}_{next(_IDS)}")
    c << body
    tip_edge = edge_coupler("WG", side="left")
    records = []
    for k, rec in enumerate(recs):
        label = f"T{row}{column(k)}"
        for side, y in (("left", rec["y_left"]), ("right", rec["y_right"])):
            ec = c << edge_coupler(
                "WG", bus_width=test_band.BUS_WIDTH, side=side, label=label, label_layer="LABEL"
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


def stack(blocks: list[Block], name: str) -> tuple[gf.Component, list[dict]]:
    """Stack blocks from the bottom, each moved up by a multiple of the slot pitch; returns the die and the shifted facet records."""
    cursor = END_MARGIN
    placed = []
    for b in blocks:
        lines_up = math.ceil((cursor - b.y_min) / SLOT_PITCH - ROUND_SLACK)
        shift = lines_up * SLOT_PITCH
        b.detail["shift"] = shift
        b.detail["y_range"] = (b.y_min + shift, b.y_max + shift)
        b.detail["boxes_die"] = [
            (x0, y0 + shift, x1, y1 + shift) for x0, y0, x1, y1 in b.detail.get("boxes", [])
        ]
        cursor = b.y_max + shift + BLOCK_SEPARATION
        placed.append(b)
    top = max(b.y_max + b.detail["shift"] for b in placed)
    if top > DIE_HEIGHT - END_MARGIN + 1e-6:
        raise ValueError(
            f"the blocks need {top:.0f} um of height, the die allows {DIE_HEIGHT - END_MARGIN:.0f} um"
        )
    die = gf.Component(
        name
    )  # created after the height check, so a failed attempt leaves no cell of this name
    for b in placed:
        (die << b.component).dmove((0, b.detail["shift"]))
    records = []
    for b in placed:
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


def _iter(rsi):
    while not rsi.at_end():
        yield rsi
        rsi.next()


def readback(die: gf.Component, path: str, parts_expected: int, boxes: list | None = None) -> dict:
    """Write the die, read it back: waveguide parts, minimum-space violations, pad keep-out violations, labels."""
    write_gds(die, path)
    ly = kdb.Layout()
    ly.read(path)
    top = ly.top_cell()
    lv = levels()
    wg = kdb.Region(top.begin_shapes_rec(ly.layer(*lv["wg"]))).merged()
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
    bb = top.dbbox()
    return {
        "parts": wg.count(),
        "parts_expected": parts_expected,
        "space_violations": space,
        "probe_keepout_violations": probe,
        "labels": labels,
        "bbox_um": [bb.left, bb.bottom, bb.right, bb.top],
    }


def capacity(out_dir: Path) -> dict[str, dict[int, float]]:
    """Row pitch by family and device count from the row studies (largest N that routed cleanly is the key maximum)."""
    table: dict[str, dict[int, float]] = {}
    for name in ("rows_victor_torres.json", "rows_zhu.json"):
        path = out_dir / name
        if not path.exists():
            raise FileNotFoundError(
                f"{path} is missing: run designs/victor_torres_rows.py and designs/zhu_rows.py first"
            )
        for r in json.loads(path.read_text(encoding="utf8")):
            if r["ok"]:
                table.setdefault(r["family"], {})[r["n"]] = r["row_pitch_um"]
    return table


def _author(family: str) -> str:
    return family.split("_")[0]


ROUNDING_SHARE = [
    0.5
]  # assumed value: expected share of a slot pitch lost when a block moves up to the slot grid (1.0 is the worst case)


def _step(table: dict, family: str, n: int) -> float:
    """Height a row of `n` devices takes: its pitch, the separation and the expected move to the next slot-grid line."""
    return table[family][n] + BLOCK_SEPARATION + ROUNDING_SHARE[0] * SLOT_PITCH


def _slots(family: str, n: int) -> int:
    return n if family.endswith("ref") else 2 * n


def plan(variant: dict, table: dict, free_height: float, free_slots: int) -> list[dict]:
    """Rows bottom to top: every family of `variant["order"]` once at its largest N; if they do not fit, the row with the largest height
    loses a device until they do (rows with one device are dropped last); then rows are added while height and slots allow, each time for
    the author with fewer devices."""
    rows = [{"family": f, "n": max(table[f])} for f in variant["order"]]

    def totals():
        return sum(_step(table, r["family"], r["n"]) for r in rows), sum(
            _slots(r["family"], r["n"]) for r in rows
        )

    while rows:
        height, slots = totals()
        if height <= free_height and slots <= free_slots:
            break
        count = {"torres": 0, "zhu": 0}
        for r in rows:
            count[_author(r["family"])] += r["n"]
        shrinkable = [r for r in rows if r["n"] > 1]
        if shrinkable:  # the author with more devices gives one up first, from its tallest row
            lead = max({_author(r["family"]) for r in shrinkable}, key=lambda a: count[a])
            row = max(
                (r for r in shrinkable if _author(r["family"]) == lead),
                key=lambda r: _step(table, r["family"], r["n"]),
            )
            row["n"] -= 1
        else:
            rows.pop()
    count = {"torres": 0, "zhu": 0}
    for r in rows:
        count[_author(r["family"])] += r["n"]
    cycle = list(dict.fromkeys(variant["order"]))
    k = 0
    stuck = set()
    while len(stuck) < len(cycle):
        height, slots = totals()
        pool = [f for f in cycle if f not in stuck]
        authors = {_author(f) for f in pool}
        pick = min(authors, key=lambda a: count[a])
        fam = next(f for f in pool[k % len(pool) :] + pool[: k % len(pool)] if _author(f) == pick)
        k += 1
        chosen = next(
            (
                n
                for n in sorted(table[fam], reverse=True)
                if height + _step(table, fam, n) <= free_height
                and slots + _slots(fam, n) <= free_slots
            ),
            None,
        )
        if chosen is None:
            stuck.add(fam)
            continue
        rows.append({"family": fam, "n": chosen})
        count[pick] += chosen
    return [{"kind": "dual", **r} for r in rows]


V1 = {
    "order": ["torres_dev1", "zhu_dev2", "torres_dev2", "zhu_dev3"],
    "test_band": True,
    "lines": 0,
}
V2 = {
    "order": ["torres_dev1", "zhu_dev2", "torres_dev1_ref", "zhu_dev2", "torres_dev1"],
    "test_band": True,
    "lines": 0,
}
ZHU_DIE = {"order": ["zhu_dev2", "zhu_dev3"], "test_band": False, "lines": 2}
VT_DIE = {
    "order": ["torres_dev1", "torres_dev2", "torres_dev1_ref"],
    "test_band": False,
    "lines": 2,
}


def test_blocks(variant: dict) -> list[Block]:
    """Test rows, bottom to top: the ring row and the lines; or two straight-throughs for the development dies."""
    blocks = []
    if variant["test_band"]:
        blocks.append(rings_block(test_band.calibration_set(), "1"))
        blocks.append(lines_block(test_band.line_blocks_spec(), "2"))
    elif variant["lines"]:
        blocks.append(
            lines_block(
                [
                    {"name": f"straight_{i + 1}", "kind": "straight"}
                    for i in range(variant["lines"])
                ],
                "1",
            )
        )
    return blocks


def free_budget(tests: list[Block]) -> tuple[float, int]:
    """Height and slots left for device rows after the test rows (each moves up by whole slot pitches)."""
    height = sum((b.y_max - b.y_min) + BLOCK_SEPARATION + SLOT_PITCH for b in tests)
    slots = sum(b.slots_per_side for b in tests)
    usable = DIE_HEIGHT - 2 * END_MARGIN
    usable_slots = int((DIE_HEIGHT - 2 * END_MARGIN) // SLOT_PITCH)
    slot_count = usable_slots + 1
    return usable - height, slot_count - slots


def build_die(name: str, variant: dict, out_dir: Path) -> dict:
    """Plan, build, stack, read back and write one die; returns the report (placed devices per family, slots, heights, checks).

    The plan first assumes the expected loss when blocks move up to the slot grid; when the built blocks do not fit it is repeated with
    the worst case.
    """
    table = capacity(out_dir)
    tests = test_blocks(variant)
    free_height, free_slots = free_budget(tests)
    for share in (0.5, 1.0):
        ROUNDING_SHARE[0] = share
        rows = plan(variant, table, free_height, free_slots)
        duals = [dual_block(r["family"], r["n"], str(i + 1)) for i, r in enumerate(rows)]
        try:
            die, records = stack(duals + tests, name)
            break
        except ValueError:
            if share == 1.0:
                raise
    ROUNDING_SHARE[0] = 0.5
    parts = sum(b.count * FAMILIES[b.family][0].parts for b in duals)
    parts += sum(b.count * (2 if b.kind == "rings" else 1) for b in tests)
    check = readback(
        die,
        str(out_dir / f"{name}.gds"),
        parts,
        [bx for b in duals + tests for bx in b.detail.get("boxes_die", [])],
    )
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
