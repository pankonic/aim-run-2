"""Frame insertion and the supplemental frame check, on the real PDK (skipped when the local setup is missing)."""

import gdsfactory as gf
import pytest

from aim_run2_pdk.config import load_config
from aim_run2_pdk.frame import add_frame, check_frame
from layout.couplers import edge_coupler


@pytest.fixture(autouse=True)
def pdk():
    try:
        from aim_run2_pdk import activate_pdk

        activate_pdk()
    except (RuntimeError, FileNotFoundError):
        pytest.skip("the local PDK is not configured")


@pytest.fixture
def root():
    cfg = load_config()
    if "AIM_PDK_ROOT" not in cfg:
        pytest.skip("AIM_PDK_ROOT is not set")
    return cfg["AIM_PDK_ROOT"]


def die_with_tips(width=6000.0, with_frame=True, root=None):
    c = gf.Component()
    for y in (1000.0, 2000.0):
        left = c << edge_coupler("WG", side="left")
        left.dmove((0, y))
        right = c << edge_coupler("WG", side="right")
        right.dmove((width, y))
    if with_frame:
        add_frame(c, root)
    return c


def test_die_with_frame_passes(root, tmp_path):
    c = die_with_tips(root=root)
    c.write_gds(tmp_path / "ok.gds")
    result = check_frame(
        tmp_path / "ok.gds", root, expected_tips=4
    )  # test value: two couplers on each side
    assert result["frame_present"] and result["frame_matches_foundry_file"]
    assert result["violations"] == []


def test_missing_frame_fails(root, tmp_path):
    c = die_with_tips(with_frame=False)
    c.write_gds(tmp_path / "none.gds")
    result = check_frame(tmp_path / "none.gds", root)
    assert not result["frame_present"]
    assert any("no frame" in v for v in result["violations"])


def test_tip_depth_outside_the_range_fails(root, tmp_path):
    c = gf.Component()
    left = c << edge_coupler("WG", side="left")
    left.dmove((-8.0, 1000.0))  # test value: moves the tip so that it reaches deeper than allowed
    add_frame(c, root)
    c.write_gds(tmp_path / "deep.gds")
    result = check_frame(tmp_path / "deep.gds", root)
    assert any("reaches" in v for v in result["violations"])


def test_metal_near_the_frame_fails(root, tmp_path):
    c = die_with_tips(root=root)
    x0, y0, size = 1.0, 3000.0, 29.0  # test value: a pad-level piece close to the frame
    c.add_polygon([(x0, y0), (x0 + size, y0), (x0 + size, y0 + size), (x0, y0 + size)], layer="PAD")
    c.write_gds(tmp_path / "metal.gds")
    result = check_frame(tmp_path / "metal.gds", root)
    assert any("'line'" in v for v in result["violations"])


def test_wrong_tip_count_fails(root, tmp_path):
    c = die_with_tips(root=root)
    c.write_gds(tmp_path / "count.gds")
    result = check_frame(
        tmp_path / "count.gds", root, expected_tips=5
    )  # test value: one more than there are
    assert any("expected 5" in v for v in result["violations"])
