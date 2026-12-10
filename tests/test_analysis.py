"""SAX analysis on its own inputs (no dies needed): physical sanity of the circuits and the figures of merit. Results are predictions."""

import math

import numpy as np
import pytest

from analysis import inputs, models, simulate

Q0 = 3e6  # test value: intrinsic Q


@pytest.fixture(scope="module")
def zhu_model():
    return models.build(models.zhu_netlist())


@pytest.fixture(scope="module")
def torres_model():
    return models.build(models.torres_netlist())


def test_critically_coupled_ring_is_deeper_than_an_under_coupled_one():
    critical = simulate.ring_spectrum(225.726, 2.1138, Q0, Q0)  # test value: Qe equal to Q0
    weak = simulate.ring_spectrum(225.726, 2.1138, Q0, 100 * Q0)  # test value
    assert critical["dip_db"] < -25
    assert weak["dip_db"] > critical["dip_db"] + 15


def test_loaded_q_combines_the_rates():
    r = simulate.ring_spectrum(225.726, 2.1138, Q0, Q0)
    assert r["loaded_q"] == pytest.approx(Q0 / 2)


def test_k2_follows_the_external_q():
    a = simulate.bus_k2(1e6, 225.0, 2.1)  # test value
    b = simulate.bus_k2(2e6, 225.0, 2.1)  # test value
    assert a == pytest.approx(2 * b)


def test_strong_ring_ring_coupling_splits_the_drop_resonance_by_twice_g(zhu_model):
    j = 1.357  # test value: J/2pi in GHz
    m = simulate.zhu_metrics("design1", j, 10e6, zhu_model)
    assert m["splitting_ghz"] == pytest.approx(2 * j, rel=0.2)
    assert m["gamma"] > 1


def test_power_is_conserved_or_lost(zhu_model):
    wls = simulate.wavelengths(0.4, 401)
    sp = simulate.spectrum(
        zhu_model, simulate.zhu_settings("design1", 1.357, Q0), wls, "in", ["thru", "drop"]
    )  # test value: J/2pi in GHz
    assert np.all(sp["thru"] + sp["drop"] <= 1 + 1e-6)


def test_aux_ring_shifts_the_main_resonance(torres_model):
    r = simulate.torres_shift("design1", 1.642, Q0, torres_model, steps=21)  # test value: J/2pi in GHz
    assert 0.1 < r["shift_ghz"] < 3 * 1.642
    assert r["main_extinction_db"] < -3


def test_heater_alignment_peaks_near_zero_phase(zhu_model):
    h = simulate.heater_alignment(
        "design1", 1.357, Q0, zhu_model, steps=21
    )  # test value: J/2pi in GHz
    assert abs(h["best_phase_rad"]) < 0.5
    assert 0 < h["half_range_rad"] < 2 * math.pi


def test_loss_budget_adds_up():
    r = simulate.path_loss_db(5000.0, 40, 2)  # test value
    assert r["total_db"] == pytest.approx(
        r["propagation_db"] + r["bend_db"] + r["crossing_db"] + r["facet_db"]
    )
    assert r["propagation_db"] == pytest.approx(inputs.PROPAGATION_DB_PER_CM * 0.5)


def test_point_coupler_table_is_monotonic_and_clamped():
    a, b = simulate.point_qe(0.5), simulate.point_qe(0.9)  # test value: spacings in um
    assert b > a
    assert simulate.point_qe(0.1) == pytest.approx(
        inputs.POINT_QE_TABLE[0][1] * 1e6
    )  # test value: clamped below the table
