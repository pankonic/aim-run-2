"""Edge coupler: inverse taper whose tip penetrates the dicing band, plus an access waveguide."""

import gdsfactory as gf

from layout.constraints import Assumptions, Constraints, get_assumptions, get_constraints

SIDES = ("left", "right")


def _validate(
    rules: Constraints,
    tip_width: float,
    length: float,
    bus_width: float,
    access_length: float,
    facet_overlap: float,
    dicing_margin: float,
    side: str,
):
    if side not in SIDES:
        raise ValueError(
            f"side must be one of {SIDES} (facets are on the left and right edges only)"
        )
    if length <= 0 or access_length < 0:
        raise ValueError("length must be > 0 and access_length >= 0")
    if tip_width < rules.wg_min_width:
        raise ValueError("tip_width is below the waveguide minimum width")
    if bus_width < tip_width:
        raise ValueError("bus_width must be >= tip_width")
    lo, hi = rules.dicing_overlap_min + dicing_margin, rules.dicing_overlap_max - dicing_margin
    if not lo <= facet_overlap <= hi:
        raise ValueError("facet_overlap is outside the permitted dicing-band overlap minus margin")
    if length <= facet_overlap:
        raise ValueError("length must exceed facet_overlap so the taper reaches the die interior")


@gf.cell
def _edge_coupler_cell(
    layer: gf.typings.LayerSpec,
    tip_width: float,
    length: float,
    bus_width: float,
    access_length: float,
    facet_overlap: float,
    side: str,
    label: str,
    label_layer: gf.typings.LayerSpec | None,
    label_offset: float,
) -> gf.Component:
    c = gf.Component()
    xs_tip = gf.cross_section.cross_section(width=tip_width, layer=layer)
    xs_bus = gf.cross_section.cross_section(width=bus_width, layer=layer)
    taper = c << gf.components.taper(
        length=length, width1=tip_width, width2=bus_width, cross_section=xs_tip
    )
    taper.dmove((-facet_overlap, 0))
    end = taper.ports["o2"]
    if access_length > 0:
        acc = c << gf.components.straight(length=access_length, cross_section=xs_bus)
        acc.connect("o1", end)
        end = acc.ports["o2"]
    c.add_port(name="o1", port=end)
    if label and label_layer is not None:
        # label sits just inside the die, beside the taper, at the facet end (before mirroring)
        c.add_label(label, position=(facet_overlap * 0, label_offset), layer=label_layer)
    if side == "right":
        c.dmirror_x()
    c.info["tip_width"] = tip_width
    c.info["length"] = length
    c.info["bus_width"] = bus_width
    c.info["facet_overlap"] = facet_overlap
    c.info["side"] = side
    c.info["label"] = label
    c.info["assumed"] = "linear taper profile; facet_overlap chosen inside band minus margin"
    return c


def edge_coupler(
    layer: gf.typings.LayerSpec,
    tip_width: float = 0.2,  # owner value
    length: float = 300.0,
    bus_width: float = 1.8,
    access_length: float = 20.0,
    facet_overlap: float | None = None,
    dicing_margin: float | None = None,
    side: str = "left",
    label: str = "",
    label_layer: gf.typings.LayerSpec | None = None,
    label_offset: float = 15.0,
    *,
    constraints: Constraints | None = None,
    assumptions: Assumptions | None = None,
) -> gf.Component:
    """Inverse taper. Local origin is the die edge (inner edge of the dicing band); the tip sits
    `facet_overlap` outside it. `label` (any string, such as a row, device and bus tag) is drawn as a text label on `label_layer`
    at the die edge, `label_offset` above the axis. side='left' runs toward +x, 'right' is mirrored. Port 'o1' is the bus end.

    `facet_overlap` and `dicing_margin` default to the active PDK's assumptions. Constraints come from the active PDK unless
    overridden. Linear taper (assumed). No loss or coupling-efficiency claim. Constraint values are checked here and
    are deliberately not part of the cached cell parameters (they would leak into cell names).
    """
    rules = get_constraints(constraints)
    assumed = get_assumptions(assumptions)
    overlap = assumed.facet_overlap if facet_overlap is None else facet_overlap
    margin = assumed.dicing_overlap_margin if dicing_margin is None else dicing_margin
    _validate(rules, tip_width, length, bus_width, access_length, overlap, margin, side)
    if label and label_layer is None:
        raise ValueError("label_layer is required when a label is given")
    return _edge_coupler_cell(
        layer,
        tip_width,
        length,
        bus_width,
        access_length,
        overlap,
        side,
        label,
        label_layer,
        label_offset,
    )
