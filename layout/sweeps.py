"""Ring-ring spacing sweeps of a row and the predicted ring-ring coupling at each point.

The sweep lists are generated from a reference, a step and the active PDK: points below the smallest allowed gap are dropped (Torres),
or the sweep starts at it (Zhu). No gap derived from a rule is written down; it is read from the active constraints when a list is made.
The coupling tables are simulated (FEM, 750 nm film, fundamental TE mode; J/2pi in GHz with J = kc * sqrt(FSR_A * FSR_B) / (2 pi)).
"""

import math

from configs import load
from layout.constraints import get_constraints

ROUNDING_EPS = 1e-9  # floating-point slack when comparing sweep points with the lower limit
DIGITS = 3  # sweep points are written to the nanometre
SNAP_MARGIN = load("defaults")["die"]["snap_margin"]  # keeps a measured gap at or above the allowed gap after snapping

J_TABLES: dict[str, tuple[tuple[float, ...], tuple[float, ...]]] = {}  # family -> (spacings in um, J/2pi in GHz); see register_coupling


def register_coupling(family: str, spacing_um: tuple[float, ...], j_over_2pi_ghz: tuple[float, ...]) -> None:
    """Give the lookup table (simulated J/2pi against ring-ring spacing) of a device family."""
    J_TABLES[family] = (spacing_um, j_over_2pi_ghz)


def smallest_allowed_gap() -> float:
    """The smallest gap a sweep may use (um): the active PDK's allowed gap plus a snapping margin."""
    return get_constraints().wg_rec_space + SNAP_MARGIN


def around(reference: float, step: float, count: int) -> list[float]:
    """`count` points centred on `reference`, spaced by `step`; points below the smallest allowed gap are dropped."""
    floor = smallest_allowed_gap()
    pts = [round(reference + (k - (count - 1) / 2) * step, DIGITS) for k in range(count)]
    return [p for p in pts if p >= floor - ROUNDING_EPS]


def window(reference: float, step: float, count: int) -> list[float]:
    """`count` points from `reference` - m * step upward, where m is the largest number of steps below the reference that
    keeps every point at or above the smallest allowed gap, at most count // 2. The reference is always a point of the list."""
    floor = smallest_allowed_gap()
    below = min(count // 2, math.floor((reference - floor) / step + ROUNDING_EPS))
    return [round(reference + (k - below) * step, DIGITS) for k in range(count)]


def from_floor(step: float, count: int) -> list[float]:
    """`count` points starting at the smallest allowed gap, spaced by `step`."""
    floor = smallest_allowed_gap()
    return [round(floor + k * step, DIGITS) for k in range(count)]


def predicted_j(table: str, spacing: float) -> float | None:
    """Log-linear interpolation of the simulated J/2pi (GHz); None outside the simulated range."""
    xs, js = J_TABLES[table]
    if not xs[0] <= spacing <= xs[-1]:
        return None
    for i in range(len(xs) - 1):
        if xs[i] <= spacing <= xs[i + 1]:
            t = (spacing - xs[i]) / (xs[i + 1] - xs[i])
            return math.exp(math.log(js[i]) + t * (math.log(js[i + 1]) - math.log(js[i])))
    return None
