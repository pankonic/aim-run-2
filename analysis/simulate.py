"""Predicted spectra and figures of merit of the devices from the SAX circuits. Every result is a prediction, not a measurement."""

import math

import jax.numpy as jnp
import numpy as np
from scipy.signal import find_peaks

from analysis import inputs, models

C = models.C
UM = 1e-6
NM_TO_UM = 1e-3  # unit conversion
DB_FLOOR = 1e-12  # numerical floor of a power ratio before the dB conversion


def db(power):
    """Power ratio in dB (floored)."""
    return float(10 * np.log10(max(float(power), DB_FLOOR)))


def ring_loss_alpha(q0: float, ng: float, wl_um: float = inputs.LAMBDA0) -> float:
    """Power loss per um of a ring with intrinsic Q `q0`: alpha = omega / (Q0 v_g)."""
    omega = 2 * math.pi * C / (wl_um * UM)
    return omega / (q0 * C / ng) * UM


def length_um(radius: float) -> float:
    return 2 * math.pi * radius


def bus_k2(qe: float, radius: float, ng: float, wl_um: float = inputs.LAMBDA0) -> float:
    """Power coupling per pass of a bus coupler with external Q `qe`: K = kappa_e T, kappa_e = omega / Qe, T = ng L / c."""
    omega = 2 * math.pi * C / (wl_um * UM)
    return float(omega / qe * ng * length_um(radius) * UM / C)


def ring_ring_k2(j_ghz: float, a: dict, b: dict) -> float:
    """Power coupling of a ring-ring coupler from J/2pi in GHz: field coupling kc = G sqrt(T_A T_B), G = 2 pi J."""
    ta = a["ng"] * length_um(a["radius"]) * UM / C
    tb = b["ng"] * length_um(b["radius"]) * UM / C
    kc = 2 * math.pi * j_ghz * 1e9 * math.sqrt(ta * tb)
    return float(kc**2)


def resonance_offset(radius: float, ng: float, wl_um: float = inputs.LAMBDA0) -> float:
    """Phase offset (rad) that puts a resonance of the ring at the pump wavelength."""
    return float(-(2 * math.pi * ng * length_um(radius) / wl_um) % (2 * math.pi))


def wavelengths(span_nm: float, points: int = 801) -> jnp.ndarray:
    offsets_nm = jnp.linspace(-span_nm / 2, span_nm / 2, points)
    return inputs.LAMBDA0 + offsets_nm * NM_TO_UM


def _half(ring: dict, q0: float, shift: float = 0.0) -> dict:
    return {
        "length": length_um(ring["radius"]) / 2,
        "ng": ring["ng"],
        "phi0": resonance_offset(ring["radius"], ring["ng"]) / 2 + shift / 2,
        "alpha": ring_loss_alpha(q0, ring["ng"]),
    }


def zhu_settings(
    dev: str, j_ghz: float, q0: float, shift_rc: float = 0.0, shift_nr: float = 0.0
) -> dict:
    d = inputs.ZHU[dev]
    rc, nr = d["rc"], d["nr"]
    return {
        "dc1": {"k2": bus_k2(rc["qe"], rc["radius"], rc["ng"])},
        "dc2": {"k2": ring_ring_k2(j_ghz, rc, nr)},
        "dc3": {"k2": bus_k2(nr["qe"], nr["radius"], nr["ng"])},
        "rcA": _half(rc, q0, shift_rc),
        "rcB": _half(rc, q0),
        "nrA": _half(nr, q0, shift_nr),
        "nrB": _half(nr, q0),
    }


def torres_settings(dev: str, j_ghz: float, q0: float, shift_aux: float = 0.0) -> dict:
    d = inputs.TORRES[dev]
    main, aux = d["main"], d["aux"]
    return {
        "dcm": {"k2": bus_k2(main["qe"], main["radius"], main["ng"])},
        "dca": {"k2": bus_k2(aux["qe"], aux["radius"], aux["ng"])},
        "dcr": {"k2": ring_ring_k2(j_ghz, main, aux)},
        "dct": {"k2": bus_k2(d["bus2_qe"], main["radius"], main["ng"])},
        "mA": {
            **_half(main, q0),
            "length": length_um(main["radius"]) / 3,
            "phi0": resonance_offset(main["radius"], main["ng"]) / 3,
        },
        "mB": {
            **_half(main, q0),
            "length": length_um(main["radius"]) / 3,
            "phi0": resonance_offset(main["radius"], main["ng"]) / 3,
        },
        "mC": {
            **_half(main, q0),
            "length": length_um(main["radius"]) / 3,
            "phi0": resonance_offset(main["radius"], main["ng"]) / 3,
        },
        "aA": _half(aux, q0, shift_aux),
        "aB": _half(aux, q0),
    }


def spectrum(model, settings: dict, wls, source: str, outputs: list[str]) -> dict[str, np.ndarray]:
    """Power transmission from `source` to each of `outputs` over the wavelengths `wls`."""
    s = model(wl=wls, **settings)
    return {o: np.abs(np.asarray(s[(source, o)])) ** 2 for o in outputs}


def to_ghz(wls) -> np.ndarray:
    """Frequency offset (GHz) from the pump of each wavelength."""
    f = C / (np.asarray(wls) * UM)
    return (f - C / (inputs.LAMBDA0 * UM)) / 1e9


def peaks(x_ghz: np.ndarray, y: np.ndarray, prominence: float = 0.01) -> np.ndarray:
    idx, _ = find_peaks(y, prominence=prominence)
    return x_ghz[idx]


def zhu_gamma(dev: str, j_ghz: float, q0: float) -> float:
    """Pump enhancement Gamma = 4 G^2 / (kappa_RC kappa_NR) (Zhu Eq. 2) with loaded rates kappa = kappa_e + kappa_0."""
    d = inputs.ZHU[dev]
    omega = 2 * math.pi * C / (inputs.LAMBDA0 * UM)
    g = 2 * math.pi * j_ghz * 1e9
    k_rc = omega / d["rc"]["qe"] + omega / q0
    k_nr = omega / d["nr"]["qe"] + omega / q0
    return 4 * g * g / (k_rc * k_nr)


def zhu_metrics(dev: str, j_ghz: float, q0: float, model) -> dict:
    """Splitting of the drop resonance (GHz), drop extinction (dB), through dip depth (dB) and Gamma at the pump."""
    wls = wavelengths(0.4, 1601)
    sp = spectrum(model, zhu_settings(dev, j_ghz, q0), wls, "in", ["thru", "drop"])
    x = to_ghz(wls)
    drop_peaks = peaks(x, sp["drop"], prominence=0.02 * max(sp["drop"].max(), 1e-12))
    near = drop_peaks[np.abs(drop_peaks) < 15]
    splitting = float(near.max() - near.min()) if len(near) >= 2 else 0.0
    return {
        "splitting_ghz": splitting,
        "drop_peak": float(sp["drop"].max()),
        "thru_dip_db": db(sp["thru"].min()),
        "gamma": zhu_gamma(dev, j_ghz, q0),
    }


def torres_shift(dev: str, j_ghz: float, q0: float, model, steps: int = 41) -> dict:
    """Largest shift (GHz) of the main-ring resonance near the pump while the aux ring is tuned over one cycle of its phase, and the extinctions."""
    wls = wavelengths(0.2, 1201)
    x = to_ghz(wls)
    centres, depth = [], []
    for phase in np.linspace(0, 2 * math.pi, steps, endpoint=False):
        sp = spectrum(model, torres_settings(dev, j_ghz, q0, float(phase)), wls, "in", ["thru"])
        k = int(np.argmin(sp["thru"]))
        centres.append(x[k])
        depth.append(sp["thru"][k])
    centres = np.asarray(centres)
    return {
        "shift_ghz": float(centres.max() - centres.min()),
        "main_extinction_db": db(min(depth)),
    }


def heater_alignment(dev: str, j_ghz: float, q0: float, model, steps: int = 41) -> dict:
    """Zhu: highest drop transmission over a short spectrum while the RC ring phase is shifted over one cycle.

    Returns the phase of the best alignment and the phase range (rad) where the drop peak stays above half of its best value: the tuning the RC
    heater must provide to bring the RC resonance onto the NR resonance. No power-to-phase conversion is claimed.
    """
    wls = wavelengths(0.2, 401)
    phases = np.linspace(-math.pi, math.pi, steps)
    peak = []
    for phase in phases:
        sp = spectrum(
            model, zhu_settings(dev, j_ghz, q0, shift_rc=float(phase)), wls, "in", ["drop"]
        )
        peak.append(float(sp["drop"].max()))
    peak = np.asarray(peak)
    above = phases[peak >= peak.max() / 2]
    return {
        "best_phase_rad": float(phases[int(np.argmax(peak))]),
        "best_drop": float(peak.max()),
        "half_range_rad": float(above.max() - above.min()),
    }


def path_loss_db(length_um_: float, bends: int, crossings: int) -> dict:
    """Predicted insertion loss of one facet path: propagation, bends, metal crossings and the facet (assumed values)."""
    prop = inputs.PROPAGATION_DB_PER_CM * length_um_ * 1e-4
    bend = inputs.BEND_DB_PER_90 * bends
    cross = inputs.CROSSING_DB * crossings
    return {
        "propagation_db": prop,
        "bend_db": bend,
        "crossing_db": cross,
        "facet_db": inputs.FACET_DB,
        "total_db": prop + bend + cross + inputs.FACET_DB,
    }


def point_qe(spacing: float) -> float:
    """Qe (as a number) of a point-coupled test ring at the spacing, log-linear in the simulated table (clamped at its ends)."""
    xs = [p[0] for p in inputs.POINT_QE_TABLE]
    ys = [math.log(p[1] * 1e6) for p in inputs.POINT_QE_TABLE]
    return math.exp(float(np.interp(spacing, xs, ys)))


def ring_spectrum(
    radius: float, ng: float, q0: float, qe: float, span_nm: float = 0.4, points: int = 1601
) -> dict:
    """All-pass test ring: transmission over a wavelength span, its minimum, and the loaded Q."""
    model = models.build(models.ring_netlist())
    k2 = bus_k2(qe, radius, ng)
    half = {
        "length": length_um(radius),
        "ng": ng,
        "phi0": resonance_offset(radius, ng),
        "alpha": ring_loss_alpha(q0, ng),
    }
    wls = wavelengths(span_nm, points)
    s = spectrum(model, {"dc": {"k2": k2}, "ring": half}, wls, "in", ["thru"])["thru"]
    return {
        "wls": np.asarray(wls),
        "thru": s,
        "dip_db": db(s.min()),
        "k2": k2,
        "loaded_q": 1 / (1 / q0 + 1 / qe),
    }
