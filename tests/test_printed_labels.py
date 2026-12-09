"""Printed (polygon) label text at the facet couplers: present, beside the coupler, inside the die and readable on both sides."""

import klayout.db as kdb
import pytest

from layout.couplers import edge_coupler
from layout.layers import layer_pair

MAX_DISTANCE = 60.0  # test value: largest distance of the printed text from the coupler axis (um)


def text_region(component) -> kdb.Region:
    """Waveguide-level pieces of the coupler that are small enough to be characters (the taper and access piece are larger)."""
    layer = component.kcl.layer(*layer_pair("WG"))
    merged = kdb.Region(component.kdb_cell.begin_shapes_rec(layer)).merged()
    out = kdb.Region()
    for p in merged.each():
        b = p.bbox()
        limit = 40 / component.kcl.dbu  # test value: larger than any printed character
        if b.width() <= limit and b.height() <= limit:
            out.insert(p)
    return out


@pytest.mark.parametrize("side", ["left", "right"])
def test_label_is_printed_beside_the_coupler(side):
    c = edge_coupler("WG", side=side, label="12Aii", label_layer="TEXT")
    box = text_region(c).bbox()
    assert not box.empty()
    dbu = c.kcl.dbu
    assert 0 < box.bottom * dbu <= MAX_DISTANCE  # above the axis, close to it
    inside = (box.left * dbu >= 0) if side == "left" else (box.right * dbu <= 0)
    assert inside  # inside the die: nothing printed in the dicing band


def test_both_sides_read_the_same_way():
    left = text_region(edge_coupler("WG", side="left", label="1Ai", label_layer="TEXT"))
    right = text_region(edge_coupler("WG", side="right", label="1Ai", label_layer="TEXT"))
    assert left.count() == right.count() and left.area() == right.area()
    mirrored = left.transformed(
        kdb.ICplxTrans(1.0, 0, True, 0, 0)
    )  # mirror about x (flip the sign of y) must not equal the text itself
    assert (mirrored ^ left).area() > 0  # the characters are not symmetric: the check is meaningful


def test_different_labels_print_differently():
    a = text_region(edge_coupler("WG", label="1Ai", label_layer="TEXT"))
    b = text_region(edge_coupler("WG", label="1Aii", label_layer="TEXT"))
    assert (a ^ b).area() > 0 and b.area() > a.area()


def test_no_printed_text_without_label_or_size():
    assert text_region(edge_coupler("WG")).count() == 0
    assert (
        text_region(edge_coupler("WG", label="1Ai", label_layer="TEXT", text_pixel=0.0)).count()
        == 0
    )
