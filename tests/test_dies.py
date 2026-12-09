"""A small die on the real PDK: blocks stack on the common slot grid, labels are unique per facet and agree with the manifest."""

import itertools
import json

import pytest

from aim_run2_pdk.config import load_config
from aim_run2_pdk.frame import add_frame
from designs import die, test_band
from designs.rows import DIE_HEIGHT, SLOT_PITCH


@pytest.fixture(autouse=True)
def pdk():
    """Overrides the conftest fixture: these tests run on the real PDK or are skipped."""
    try:
        from aim_run2_pdk import activate_pdk

        activate_pdk()
    except (RuntimeError, FileNotFoundError):
        pytest.skip("the local PDK is not configured")


@pytest.fixture(scope="module")
def mini(tmp_path_factory):
    from aim_run2_pdk import activate_pdk

    activate_pdk()
    out = tmp_path_factory.mktemp("die")
    rings = test_band.calibration_set()[:2]
    blocks = [
        die.dual_block("zhu_dev2", 2, "1"),
        die.rings_block(rings, "1"),
        die.lines_block(
            [
                {"name": "straight_1", "kind": "straight"},
                {"name": "crossings_10", "kind": "crossings", "count": 10},
            ],
            "2",
        ),
    ]
    c, records = die.stack(blocks, "mini_die")
    parts = 2 * 4 + 2 * 2 + 2
    root = load_config().get("AIM_PDK_ROOT")
    if not root:
        pytest.skip("AIM_PDK_ROOT is not set")
    add_frame(c, root)
    check = die.readback(
        c,
        str(out / "mini_die.gds"),
        parts,
        [bx for b in blocks for bx in b.detail.get("boxes_die", [])],
        pdk_root=root,
        tips=2 * sum(b.slots_per_side for b in blocks),
    )
    die.write_manifest(out, "mini_die", blocks, records, {"name": "mini_die"})
    return out, blocks, records, check


def test_every_coupler_sits_on_the_slot_grid(mini):
    _, _, records, _ = mini
    assert records
    for r in records:
        assert r["slot_y_die"] / SLOT_PITCH == pytest.approx(
            round(r["slot_y_die"] / SLOT_PITCH), abs=1e-4
        )


def test_slots_are_unique_per_facet_and_one_pitch_apart(mini):
    _, _, records, _ = mini
    for side in ("left", "right"):
        ys = sorted(r["slot_y_die"] for r in records if r["side"] == side)
        assert len({round(y, 3) for y in ys}) == len(ys)
        assert all(b - a >= SLOT_PITCH - 1e-3 for a, b in itertools.pairwise(ys))
        assert ys[0] >= die.END_MARGIN and ys[-1] <= DIE_HEIGHT - die.END_MARGIN


def test_labels_are_unique_per_facet_and_match_the_manifest(mini):
    out, _, records, check = mini
    manifest = json.loads((out / "mini_die.manifest.json").read_text(encoding="utf8"))["couplers"]
    for side in ("left", "right"):
        labels = [m["label"] for m in manifest if m["side"] == side]
        assert len(labels) == len(set(labels))
    gds = sorted(check["labels"])
    assert gds == sorted(
        m["label"] for m in manifest
    )  # every label of the GDS is in the manifest at its coupler and the reverse
    assert len(records) == len(manifest)


def test_no_crossing_no_overlap_and_probe_keepout(mini):
    _, _, _, check = mini
    assert check["parts"] == check["parts_expected"]
    assert check["space_violations"] == 0
    assert check["probe_keepout_violations"] == 0


def test_die_stays_inside_the_frame(mini):
    _, _, _, check = mini
    left, bottom, right, top = check["bbox_um"]
    assert bottom >= 0 and top <= DIE_HEIGHT
    assert (
        left >= -die.get_constraints().wg_to_dicing - 20
        and right <= 6000 + die.get_constraints().wg_to_dicing + 20
    )  # test value: coupler tips overlap the dicing band


def test_lines_block_labels_are_in_the_gds(mini):
    _, _, _, check = mini
    assert "T2A" in check["labels"] and "T2B" in check["labels"]


def test_the_die_holds_the_frame_and_every_tip_reaches_into_it(mini):
    _, _, _, check = mini
    assert check["frame"]["frame_present"] and check["frame"]["frame_matches_foundry_file"]
    assert check["frame"]["violations"] == []


def test_printed_text_pieces_match_the_labels(mini):
    _, _, records, check = mini
    assert check["text_parts"] == sum(die.printed_parts(r["label"]) for r in records)


def test_every_coupler_has_printed_text_within_the_set_distance(mini):
    from designs.verify_dies import printed_labels

    out, _, _, _ = mini
    manifest = json.loads((out / "mini_die.manifest.json").read_text(encoding="utf8"))["couplers"]
    result = printed_labels(out / "mini_die.gds", manifest, SLOT_PITCH)
    assert result["couplers"] == len(manifest) and result["without_printed_text"] == []
    assert result["wrong_piece_count"] == []
    assert result["unique_per_facet"]
