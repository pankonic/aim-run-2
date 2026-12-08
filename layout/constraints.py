"""Technology constraints a layout factory needs, read from the ACTIVE PDK (gf.Pdk.constants). PDK-agnostic.

A PDK package builds one `LayoutConstraints` and passes it as `constants=` when it creates its `gf.Pdk` (the same pattern GDSFactory
uses for its own constants). Every field defaults to NaN so a value the PDK forgot to set is caught. All lengths are in micrometres
(areas in square micrometres).
"""

import math
from dataclasses import dataclass, fields

import gdsfactory as gf
from kfactory.layout import Constants
from pydantic import ConfigDict


@dataclass(frozen=True)
class Constraints:
    """Hard limits the technology imposes (checked by the factories)."""

    wg_min_width: float
    wg_min_space: float
    wg_rec_space: float
    heater_min_width: float
    heater_min_space: float
    heater_min_area: float
    via_size: float
    via_space: float
    via_in_line: float
    via_in_metal: float
    line_min_width: float
    line_min_space: float
    line_min_area: float
    wg_to_dicing: float
    curve_max_edge: float
    dicing_overlap_min: float
    dicing_overlap_max: float
    opening_min_width: float
    opening_space: float
    opening_min_area: float
    opening_in_line: float
    opening_required_area: float


@dataclass(frozen=True)
class Assumptions:
    """Design choices that are not technology limits; recorded as assumed in metadata."""

    pad_size: float
    pad_pitch: float
    opening_margin_extra: float
    heater_width: float
    via_pitch: float
    patch_margin: float
    facet_overlap: float
    dicing_overlap_margin: float


CONSTRAINT_KEYS = tuple(f.name for f in fields(Constraints))
ASSUMPTION_KEYS = tuple(f.name for f in fields(Assumptions))


class LayoutConstraints(Constants):
    """The PDK constants the layout code reads. Unknown attributes are rejected; unset fields stay NaN."""

    model_config = ConfigDict(arbitrary_types_allowed=True, extra="forbid")

    wg_min_width: float = math.nan
    wg_min_space: float = math.nan
    wg_rec_space: float = math.nan
    heater_min_width: float = math.nan
    heater_min_space: float = math.nan
    heater_min_area: float = math.nan
    via_size: float = math.nan
    via_space: float = math.nan
    via_in_line: float = math.nan
    via_in_metal: float = math.nan
    line_min_width: float = math.nan
    line_min_space: float = math.nan
    line_min_area: float = math.nan
    wg_to_dicing: float = math.nan
    curve_max_edge: float = math.nan
    dicing_overlap_min: float = math.nan
    dicing_overlap_max: float = math.nan
    opening_min_width: float = math.nan
    opening_space: float = math.nan
    opening_min_area: float = math.nan
    opening_in_line: float = math.nan
    opening_required_area: float = math.nan
    pad_size: float = math.nan
    pad_pitch: float = math.nan
    opening_margin_extra: float = math.nan
    heater_width: float = math.nan
    via_pitch: float = math.nan
    patch_margin: float = math.nan
    facet_overlap: float = math.nan
    dicing_overlap_margin: float = math.nan


def _active() -> LayoutConstraints:
    consts = gf.get_active_pdk().constants
    if not isinstance(consts, LayoutConstraints):
        raise TypeError(
            "the active PDK's constants are not a LayoutConstraints (the PDK package must pass one as constants=)"
        )
    return consts


def _pick(cls, keys, consts: LayoutConstraints, what: str):
    unset = [k for k in keys if math.isnan(getattr(consts, k))]
    if unset:
        raise KeyError(f"active PDK constants leave {what} values unset: {unset}")
    return cls(**{k: getattr(consts, k) for k in keys})


def get_constraints(override: Constraints | None = None) -> Constraints:
    """The active PDK's constraints, or `override` when given (tests)."""
    return (
        override
        if override is not None
        else _pick(Constraints, CONSTRAINT_KEYS, _active(), "constraint")
    )


def get_assumptions(override: Assumptions | None = None) -> Assumptions:
    return (
        override
        if override is not None
        else _pick(Assumptions, ASSUMPTION_KEYS, _active(), "assumption")
    )


def effective_curve_edge(constraints: Constraints | None = None) -> float:
    """Longest chord we draw on a curve: the technology limit minus the worst growth from snapping both ends to the grid."""
    snap_growth = 2 * gf.kcl.dbu
    return get_constraints(constraints).curve_max_edge - snap_growth
