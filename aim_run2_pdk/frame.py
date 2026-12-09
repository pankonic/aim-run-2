"""The foundry chip frame (the dicing-channel level around the die) and a local supplemental check of a die against it.

The frame geometry is read from the local PDK folder at run time and is never stored in Git. `add_frame` puts it into a die component;
`check_frame` reads a GDS back and reports what the official deck does not cover: whether the frame is present and unchanged, where the
waveguides cross into the frame, and what else comes near it. No rule value is written here: limits come from the active constraints.
This is a supplemental local check, not the foundry deck and not a release test.
"""

from pathlib import Path

import gdsfactory as gf
import klayout.db as kdb

from aim_run2_pdk.drc import FRAME_RELATIVE
from layout.constraints import get_constraints
from layout.layers import layer_pair, levels

FRAME_LEVEL = "DICING"
KEEP_AWAY_LEVELS = (
    "heater",
    "via",
    "line",
    "opening",
)  # levels that keep a distance from the frame
DIGITS = 3


def frame_path(pdk_root: str | Path) -> Path:
    path = Path(pdk_root) / FRAME_RELATIVE
    if not path.is_file():
        raise FileNotFoundError("chip frame file not found under the PDK root")
    return path


def frame_region(pdk_root: str | Path, dbu: float) -> kdb.Region:
    """All frame shapes of the foundry frame file, as a merged region in database units of `dbu`."""
    ly = kdb.Layout()
    ly.read(str(frame_path(pdk_root)))
    scale = ly.dbu / dbu
    out = kdb.Region()
    top = ly.top_cell()
    for index in ly.layer_indexes():
        out.insert(
            top.begin_shapes_rec(index)
        )  # insert copies the shapes; a region built from the iterator would refer to `ly`
    if abs(scale - 1.0) > 0:
        out = out.transformed(kdb.ICplxTrans(scale))
    return out


def add_frame(component: gf.Component, pdk_root: str | Path) -> int:
    """Add the foundry frame to `component` on the dicing level (read at run time); returns the number of polygons."""
    dbu = gf.kcl.dbu
    count = 0
    for polygon in frame_region(pdk_root, dbu).each():
        hull = [(p.x * dbu, p.y * dbu) for p in polygon.each_point_hull()]
        holes = [
            [(p.x * dbu, p.y * dbu) for p in polygon.each_point_hole(h)]
            for h in range(polygon.holes())
        ]
        if holes:
            raise ValueError("the frame polygon has holes; expected plain strips")
        component.add_polygon(hull, layer=FRAME_LEVEL)
        count += 1
    return count


def _inner_box(frame: kdb.Region) -> kdb.Box:
    """The opening of the frame (the usable area): the bounding box of what the strips enclose."""
    outer = kdb.Region(frame.bbox())
    holes = outer - frame
    return holes.bbox()


def check_frame(gds: str | Path, pdk_root: str | Path, expected_tips: int | None = None) -> dict:
    """Read `gds` and compare it with the foundry frame. Returns the findings and a list of violations (empty when the die passes)."""
    rules = get_constraints()
    ly = kdb.Layout()
    ly.read(str(gds))
    dbu = ly.dbu
    top = ly.top_cell()
    lv = levels()

    def region(pair):
        return kdb.Region(top.begin_shapes_rec(ly.layer(*pair))).merged()

    diam = region(layer_pair(FRAME_LEVEL))
    frame = frame_region(pdk_root, dbu).merged()
    violations: list[str] = []
    present = not diam.is_empty()
    matches = present and (diam ^ frame).is_empty()
    if not present:
        violations.append("the die holds no frame (dicing level is empty)")
    elif not matches:
        violations.append("the frame in the die differs from the foundry frame file")
    inner = _inner_box(frame)
    wg = region(lv["wg"])
    reach = wg & diam
    depths = []
    for p in reach.each():
        b = p.bbox()
        side_strip = (
            b.center().x < inner.left or b.center().x > inner.right
        )  # left or right strip of the frame
        depth = (
            b.width() if side_strip else b.height()
        ) * dbu  # extent into the frame, across the strip
        depths.append(depth)
        if not rules.dicing_overlap_min < depth < rules.dicing_overlap_max:
            violations.append(
                f"a waveguide reaches {depth:.3f} um into the frame (outside the allowed range)"
            )
    if expected_tips is not None and len(depths) != expected_tips:
        violations.append(f"{len(depths)} waveguide tips reach the frame, expected {expected_tips}")
    beyond = (wg - kdb.Region(inner)) - diam
    if not beyond.is_empty():
        violations.append("waveguide outside the usable area and outside the frame")
    keep = round(rules.wg_to_dicing / dbu)
    for key in KEEP_AWAY_LEVELS:
        near = region(lv[key]).sized(keep) & diam
        if not near.is_empty():
            violations.append(f"level '{key}' is closer to the frame than the minimum distance")
    content = kdb.Region()
    for key in ("wg", *KEEP_AWAY_LEVELS):
        content += region(lv[key])
    box = content.bbox()
    margin = round(rules.dicing_overlap_max / dbu)
    if not (
        box.left >= inner.left - margin
        and box.right <= inner.right + margin
        and box.bottom >= inner.bottom
        and box.top <= inner.top
    ):
        violations.append("die content outside the usable area (beyond the tip reach)")
    return {
        "frame_present": present,
        "frame_matches_foundry_file": bool(matches),
        "tips_in_frame": len(depths),
        "tip_depth_um": [round(min(depths), DIGITS), round(max(depths), DIGITS)]
        if depths
        else None,
        "content_bbox_um": [
            round(v * dbu, DIGITS) for v in (box.left, box.bottom, box.right, box.top)
        ],
        "violations": violations,
    }
