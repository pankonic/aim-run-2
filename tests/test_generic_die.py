"""The chip-building API (layout/die.py) on a PDK of fake levels: no AIM files, no frame, families given by the caller. All values are test values."""

import json

import pytest

from layout import die, sweeps
from layout.rows import SLOT_PITCH, ZHU_DUAL
from layout.zhu import create_zhu_device
from tests.test_zhu import ARGS, RC_R
from tests.values import named_pdk

FAMILY = "generic_family"
GAPS = (0.6, 0.7)  # test value: ring-ring gaps of the two devices of a row


@pytest.fixture(autouse=True)
def fake_pdk():
    """Overrides the conftest fixture: the generic level names on fake numbers."""
    pdk = named_pdk()
    pdk.activate()
    return pdk


def make_device(device, ring_gap):
    return create_zhu_device(
        nr_radius=RC_R, rc_radius=RC_R + 22.0, nr_width=1.8, rc_width=1.5,  # test value
        **{**ARGS, "gap_rc_nr": ring_gap, "couplers": False},
    )  # fmt: skip


@pytest.fixture
def family(monkeypatch):
    monkeypatch.setitem(
        die.FAMILIES, FAMILY, (ZHU_DUAL, make_device, "d", lambda n: list(GAPS[:n]))
    )
    monkeypatch.setitem(sweeps.J_TABLES, FAMILY, ((0.5, 1.0), (2.0, 1.0)))  # test value


def test_a_die_builds_without_a_frame_and_without_aim_files(family, tmp_path):
    report = die.build_die("generic_die", {"rows": [(FAMILY, 2), (FAMILY, 2)]}, tmp_path)
    assert report["check"]["frame"] is None
    assert report["placed_per_family"] == {FAMILY: 4}
    assert report["check"]["parts"] == report["check"]["parts_expected"]
    assert report["check"]["space_violations"] == 0
    assert report["pitch_um"] == SLOT_PITCH


def test_slots_are_on_the_grid_and_labels_follow_row_and_column(family, tmp_path):
    die.build_die("generic_die", {"rows": [(FAMILY, 2), (FAMILY, 2)]}, tmp_path)
    manifest = json.loads((tmp_path / "generic_die.manifest.json").read_text(encoding="utf8"))
    couplers = manifest["couplers"]
    assert couplers and all(
        abs(c["y_um"] / SLOT_PITCH - round(c["y_um"] / SLOT_PITCH)) < 1e-6 for c in couplers
    )
    labels = {c["label"] for c in couplers}
    assert {"1Ai", "1Aii", "1Bi", "1Bii", "2Ai", "2Bii"} <= labels
    assert all(c["predicted_j_over_2pi_ghz"] is not None for c in couplers)  # inside the table


def test_a_frame_given_by_the_caller_is_added_and_checked(family, tmp_path):
    seen = []

    def check(path, tips):
        seen.append(tips)
        return {"checked": True, "content_bbox_um": [0.0, 0.0, 1.0, 1.0]}  # test value

    frame = die.Frame(add=lambda c: seen.append("add"), check=check)
    report = die.build_die("framed_die", {"rows": [(FAMILY, 2)]}, tmp_path, frame=frame)
    assert seen[0] == "add" and seen[1] == 2 * report["slots_per_side"]
    assert report["check"]["frame"]["checked"]
