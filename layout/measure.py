"""Grid snapping, polygon measurements and small drawing helpers shared by the layout modules."""

import math

import gdsfactory as gf
import klayout.db as kdb
import shapely

MEASURE_STEPS = 1  # allowed unit steps of difference after snapping
ROUNDING_EPS = 1e-9  # floating-point slack when comparing distances in um


def to_dbu(value: float) -> int:
    return round(value / gf.kcl.dbu)


def snap(value: float) -> float:
    """`value` (um) moved to the nearest grid point."""
    return to_dbu(value) * gf.kcl.dbu


def box(x0: float, y0: float, x1: float, y1: float) -> kdb.Box:
    return kdb.Box(to_dbu(x0), to_dbu(y0), to_dbu(x1), to_dbu(y1))


def rect(c: gf.Component, layer, cx: float, cy: float, wx: float, wy: float) -> None:
    """Axis-parallel rectangle of size (wx, wy) centred on (cx, cy)."""
    c.add_polygon(
        [
            (cx - wx / 2, cy - wy / 2),
            (cx + wx / 2, cy - wy / 2),
            (cx + wx / 2, cy + wy / 2),
            (cx - wx / 2, cy + wy / 2),
        ],
        layer=layer,
    )


def layer_region(c: gf.Component, layer) -> kdb.Region:
    """Merged shapes of one level of a component, instances included."""
    return kdb.Region(c.begin_shapes_rec(gf.get_layer(layer))).merged()


def _shapely(poly: kdb.Polygon) -> shapely.Polygon:
    holes = [[(p.x, p.y) for p in poly.each_point_hole(i)] for i in range(poly.holes())]
    return shapely.Polygon([(p.x, p.y) for p in poly.each_point_hull()], holes)


def region_distance(a: kdb.Region, b: kdb.Region) -> float:
    """Euclidean edge-to-edge distance (um) between two regions, measured on the polygons."""
    pa = shapely.union_all([_shapely(p) for p in a.each()])
    pb = shapely.union_all([_shapely(p) for p in b.each()])
    return pa.distance(pb) * gf.kcl.dbu


def ring_separation_at(
    x: float, bus_y: float, bus_width: float, rings: kdb.Region, window: float, reach: float
) -> float:
    """Edge-to-edge distance (um) between a straight horizontal bus and the ring polygons, inside the vertical strip x +- window.

    `reach` bounds the strip in y around the bus. Returns infinity when no ring polygon lies in the strip.
    """
    bus = kdb.Region(box(x - window, bus_y - bus_width / 2, x + window, bus_y + bus_width / 2))
    near = rings & kdb.Region(box(x - window, bus_y - reach, x + window, bus_y + reach))
    if near.is_empty():
        return math.inf
    return region_distance(bus, near)


def check_gap(
    label: str, a: kdb.Region, b: kdb.Region, wanted: float, steps: int = MEASURE_STEPS
) -> float:
    """Measured distance of two regions; raises when it differs from `wanted` by more than `steps` grid steps (default MEASURE_STEPS)."""
    got = region_distance(a, b)
    excess = abs(got - wanted) - steps * gf.kcl.dbu
    if excess > ROUNDING_EPS:
        raise ValueError(
            f"measured {label} {got:.4f} differs from the requested {wanted} by more than {steps} grid step(s)"
        )
    return got


def check_clear(label: str, a: kdb.Region, b: kdb.Region, minimum: float) -> float:
    """Measured distance of two regions; raises when it is below `minimum` (less one grid step of snapping)."""
    got = region_distance(a, b)
    if got < minimum - MEASURE_STEPS * gf.kcl.dbu:
        raise ValueError(f"{label} come closer ({got:.4f}) than {minimum}")
    return got
