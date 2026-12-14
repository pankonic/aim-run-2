"""Settings groups shared by the device factories. No defaults: the caller (a design script or a test) labels every value."""

from dataclasses import dataclass, replace

from layout import defaults
from layout.constraints import get_assumptions


@dataclass(frozen=True)
class BusSettings:
    """overhang: bus length beyond the outermost ring edge, per side; headroom: least distance of an uncoupled bus to a ring.
    end_width / end_taper: the bus narrows linearly to `end_width` over `end_taper` at its outer ends, where the facet couplers attach
    (None: the bus keeps its width to the end)."""

    overhang: float
    headroom: float
    end_width: float | None = None
    end_taper: float | None = None


@dataclass(frozen=True)
class HeaterSettings:
    """Every `ring_heater` setting that is not a technology rule or derived from the geometry."""

    via_array: tuple[int, int]
    pad_clearance: float
    lead_margin: float
    pad_standoff: float
    max_opening_deg: float
    heater_width: float | None  # None: the active PDK's assumption
    pad_size: float | None
    pad_pitch: float | None


@dataclass(frozen=True)
class CouplerSettings:
    """Every `edge_coupler` setting except layer, bus width, side and label (set per bus by the device)."""

    tip_width: float
    length: float
    access_length: float
    facet_overlap: float | None  # None: the active PDK's assumption
    dicing_margin: float | None
    label_offset: float


@dataclass(frozen=True)
class CrossingSettings:
    """Lead crossings of a bus: bridge patch to bus edge, slack added to the distance from the coupling point,
    lead run kept beyond the far bridge patch."""

    bridge_clearance: float
    coupling_margin: float
    straight_extra: float


def resolve_heater(h: HeaterSettings) -> HeaterSettings:
    """`h` with every None filled from the active PDK's assumptions."""
    a = get_assumptions()
    return replace(
        h,
        heater_width=a.heater_width if h.heater_width is None else h.heater_width,
        pad_size=a.pad_size if h.pad_size is None else h.pad_size,
        pad_pitch=a.pad_pitch if h.pad_pitch is None else h.pad_pitch,
    )


def resolve_coupler(c: CouplerSettings) -> CouplerSettings:
    """`c` with every None filled from the active PDK's assumptions."""
    a = get_assumptions()
    return replace(
        c,
        facet_overlap=a.facet_overlap if c.facet_overlap is None else c.facet_overlap,
        dicing_margin=a.dicing_overlap_margin if c.dicing_margin is None else c.dicing_margin,
    )


DEFAULT_BUS = BusSettings(**defaults.BUS)
DEFAULT_HEATER = HeaterSettings(**defaults.HEATER_SETTINGS)
DEFAULT_COUPLER = CouplerSettings(**defaults.COUPLER_SETTINGS)
DEFAULT_CROSSING = CrossingSettings(**defaults.CROSSING)
