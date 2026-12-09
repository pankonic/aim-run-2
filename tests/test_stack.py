"""Stacking of blocks by geometry: moves are whole slot pitches, blocks keep their distances, and a block may sit beside another."""

import gdsfactory as gf
import pytest

from designs import die
from designs.rows import SLOT_PITCH


@pytest.fixture(autouse=True)
def pdk():
    try:
        from aim_run2_pdk import activate_pdk

        activate_pdk()
    except (RuntimeError, FileNotFoundError):
        pytest.skip("the local PDK is not configured")


def block(name, x0, x1, y0, y1, level="WG"):
    c = gf.Component(name)
    c.add_polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], layer=level)
    bb = c.dbbox()
    return die.Block("dual", "test", 1, c, [], bb.bottom, bb.top, 1, 0.0, {"row": name})


def shifts(blocks):
    die.stack(blocks, f"stack_{blocks[0].detail['row']}_{id(blocks)}")
    return [b.detail["shift"] for b in blocks]


def test_overlapping_blocks_stack_above_each_other():
    a, b = block("a1", 100, 3000, 0, 400), block("b1", 200, 2900, 0, 400)
    s = shifts([a, b])
    slack = 1e-6  # test value
    assert b.y_min + s[1] >= a.y_max + s[0] + die.BLOCK_SEPARATION - slack


def test_shifts_are_whole_slot_pitches():
    a, b = block("a2", 100, 3000, 0, 300), block("b2", 100, 3000, 0, 300)
    assert all(abs(v / SLOT_PITCH - round(v / SLOT_PITCH)) < 1e-9 for v in shifts([a, b]))


def test_blocks_side_by_side_share_the_height():
    a, b = block("a3", 100, 1000, 0, 800), block("b3", 3000, 4000, 0, 800)
    s = shifts([a, b])
    assert s[1] == s[0]  # no overlap in x: the second block sits beside the first


def test_pad_metal_keeps_the_probe_distance_to_a_waveguide_above():
    a = block("a4", 100, 3000, 0, 300, level="PAD")  # test value
    b = block("b4", 100, 3000, 0, 300)
    s = shifts([a, b])
    gap = (b.y_min + s[1]) - (a.y_max + s[0])
    slack = 1e-6  # test value
    assert gap >= die.PROBE_KEEPOUT - slack


def test_the_first_block_respects_the_end_margin():
    a = block("a5", 100, 3000, -500, 300)
    slack = 1e-6  # test value
    assert a.y_min + shifts([a])[0] >= die.END_MARGIN - slack


def test_too_tall_a_stack_fails():
    blocks = [block(f"t{i}", 100, 3000, 0, 4000) for i in range(3)]
    with pytest.raises(ValueError):
        die.stack(blocks, "too_tall")


def test_skipped_slots_counts_gaps_per_facet():
    records = [{"side": "left", "slot_y_die": y} for y in (100.0, 227.0, 481.0)]
    records += [{"side": "right", "slot_y_die": y} for y in (100.0, 227.0)]
    assert die.skipped_slots(records) == {"left": 1, "right": 0}


def test_bend_summary_lists_routes_with_more_than_two_bends():
    records = [
        {"kind": "S", "bends": 2, "label": "1Ai", "side": "left"},
        {"kind": "L", "bends": 2, "label": "1Bi", "side": "left"},
        {"kind": "U", "bends": 4, "label": "1Ci", "side": "right"},
        {"kind": "straight", "bends": 0, "label": "T3A", "side": "left"},
    ]
    s = die.bend_summary(records)
    expected_mean, expected_max, expected_routes = 2.67, 4, 3  # test value
    assert s["routes"] == expected_routes and s["max"] == expected_max
    assert s["mean"] == pytest.approx(expected_mean)
    assert [r["label"] for r in s["more_than_two"]] == ["1Ci"]
    assert s["two_or_fewer"] == 2
