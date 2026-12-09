"""The routed alternate die: facet pitch is one parameter, bundle routes have at most two bends, labels fit the pitch."""

import pytest

from aim_run2_pdk import activate_pdk
from designs import aim_run_2, die
from designs.rows import SLOT_PITCH, TEXT_ROWS, label_kwargs, label_style
from layout import defaults
from layout.routing import RowDevice, bundle_slots

TEST_PITCH = 20.0  # test value: a pitch below the normal one


@pytest.fixture(autouse=True)
def pdk():
    """Overrides the conftest fixture: these tests run on the real PDK or are skipped."""
    try:
        activate_pdk()
    except (RuntimeError, FileNotFoundError):
        pytest.skip("the local PDK is not configured")


def _device(x0, ports):
    return RowDevice(x0, x0 + 100.0, max(y for _, y in ports.values()) + 50.0, 0.0, ports)


def test_bundle_slots_nearest_straight_and_the_rest_above_the_lanes():
    devs = [
        _device(0.0, {"t": (0.0, 520.0), "b": (0.0, 40.0)}),
        _device(200.0, {"t": (0.0, 520.0), "b": (0.0, 40.0)}),
    ]
    slots = bundle_slots(devs, "t", "b", 26.0, 40.0, 120.0)
    assert len(slots) == 4 and slots == sorted(slots, reverse=True)
    far, near = slots[:2], slots[2:]
    assert (
        near[0] == 520.0
    )  # the top port lies on a multiple of 26 only by choice of this test value
    assert all(s >= devs[0].y_top + 40.0 for s in far) and all(s % 26.0 == 0 for s in slots)
    assert near[1] <= 40.0 - 120.0  # the bottom port gets a long S below it


def test_label_style_follows_the_pitch():
    normal = (defaults.EDGE_COUPLER["text_pixel"], defaults.EDGE_COUPLER["text_offset"])
    assert label_style(SLOT_PITCH) == normal and label_kwargs(SLOT_PITCH) == {}
    pixel, offset = label_style(TEST_PITCH)
    assert pixel == defaults.EDGE_COUPLER["text_pixel_tight"]
    assert 0 < offset and offset + TEXT_ROWS * pixel < TEST_PITCH  # inside the space between two couplers


@pytest.mark.parametrize("pitch", [aim_run_2.ROUTED_SLOT_PITCH, SLOT_PITCH])
def test_the_slot_grid_follows_the_pitch_of_the_die_variant(pitch, tmp_path):
    variant = {
        "rows": [("zhu_dev2", 2)],
        "test": "lines",
        "lines": 2,
        "routed": True,
        "pitch": pitch,
    }
    report = die.build_die(f"routed_test_{pitch:g}", variant, tmp_path)
    assert report["pitch_um"] == pitch
    assert report["bends"]["max"] <= 2 and report["bends"]["zero"] >= 2
    assert report["check"]["space_violations"] == 0
    assert report["check"]["parts"] == report["check"]["parts_expected"]
    assert report["check"]["text_parts"] == report["check"]["text_parts_expected"]
    import json

    couplers = json.loads((tmp_path / f"routed_test_{pitch:g}.manifest.json").read_text())[
        "couplers"
    ]
    assert all(abs(c["y_um"] / pitch - round(c["y_um"] / pitch)) < 1e-6 for c in couplers)
