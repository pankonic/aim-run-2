"""Rows on the real PDK: a small Torres row routes without crossings ."""

import pytest

from dies import victor_torres as vt
from dies import zhu as zr
from layout.rows import TORRES_DUAL, ZHU_DUAL, build_row, check_row, gap_needed, routes

TOLERANCE = 1e-9  # test value: floating-point slack


@pytest.fixture(autouse=True)
def pdk():
    """Overrides the conftest fixture: these tests run on the real PDK or are skipped."""
    try:
        from aim_run2_pdk import activate_pdk

        activate_pdk()
    except (RuntimeError, FileNotFoundError):
        pytest.skip("the local PDK is not configured")


@pytest.mark.parametrize(
    "module, device, family", [(vt, "design1", TORRES_DUAL), (zr, "design1", ZHU_DUAL)]
)
def test_two_device_row_on_the_real_pdk(module, device, family, tmp_path):
    gaps = module.gaps_for(2)
    devices = [module.make_device(device, g) for g in gaps]
    c, records, _ = build_row(
        devices,
        family,
        routes(),
        gap_needed(routes(), 20.0),
        name=f"test_{module.__name__}_{device}",
    )  # test value
    check = check_row(c, 2, family, str(tmp_path / "row.gds"))
    assert check["parts"] == check["expected_parts"] and check["space_violations"] == 0
    assert len(records) == 8


def test_sweep_windows_contain_the_published_reference():
    from dies import victor_torres
    from layout import sweeps

    for n in (4, 5, 6):
        pts = sweeps.window(victor_torres.SWEEP_REFERENCE, victor_torres.SWEEP_STEP, n)
        assert victor_torres.SWEEP_REFERENCE in pts and len(pts) == n
        floor = sweeps.smallest_allowed_gap()
        assert all(p >= floor - TOLERANCE for p in pts)
