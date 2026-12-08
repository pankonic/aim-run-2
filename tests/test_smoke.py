import gdsfactory as gf
import klayout.db as kdb
import pytest

from aim_run2_pdk.config import REPO_ROOT


def test_generic_pdk_gds_roundtrip():
    gf.gpdk.PDK.activate()
    c = gf.components.straight(length=10, width=0.5)  # test value
    out = REPO_ROOT / "out"
    out.mkdir(exist_ok=True)
    path = out / "smoke_straight.gds"
    c.write_gds(path)

    ly = kdb.Layout()
    ly.read(str(path))
    top = ly.top_cell()
    bbox = top.dbbox()
    assert (bbox.left, bbox.bottom, bbox.right, bbox.top) == pytest.approx((0, -0.25, 10, 0.25))
    layers = {(i.layer, i.datatype) for i in ly.layer_infos()}
    assert (1, 0) in layers  # generic PDK WG layer
