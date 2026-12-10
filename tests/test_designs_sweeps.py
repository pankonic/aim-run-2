"""Row sweeps are generated from the active constraints; no spacing derived from a rule is written in the design files."""

from itertools import pairwise

import pytest

from designs import sweeps
from tests.values import named_pdk


@pytest.fixture(autouse=True)
def _activate_fake_pdk():
    named_pdk().activate()


def test_around_keeps_the_reference_in_the_middle_and_drops_points_below_the_floor(fake_rules):
    floor = sweeps.smallest_allowed_gap()
    pts = sweeps.around(floor + 0.05, 0.025, 5)  # test value
    assert pts == sorted(pts) and all(p >= floor - 1e-9 for p in pts)
    assert floor + 0.05 in [round(p, 3) for p in pts] or len(pts) < 5
    high = sweeps.around(floor + 0.5, 0.025, 5)  # test value: all points above the floor
    assert len(high) == 5 and high[2] == pytest.approx(floor + 0.5)


def test_from_floor_starts_at_the_smallest_allowed_gap(fake_rules):
    pts = sweeps.from_floor(0.05, 5)  # test value
    assert pts[0] == pytest.approx(sweeps.smallest_allowed_gap())
    assert len(pts) == 5  # test value
    assert all(b - a == pytest.approx(0.05) for a, b in pairwise(pts))  # test value


def test_predicted_j_interpolates_and_stops_at_the_table_edges():
    xs, js = sweeps.J_TABLES["torres_design1"]
    assert sweeps.predicted_j("torres_design1", xs[2]) == pytest.approx(js[2])
    mid = sweeps.predicted_j("torres_design1", (xs[2] + xs[3]) / 2)
    assert js[3] < mid < js[2]
    assert sweeps.predicted_j("torres_design1", xs[-1] + 0.1) is None  # test value
