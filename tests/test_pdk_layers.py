"""Loader and activation tests. Fake layer numbers below are NOT foundry values."""

import gdsfactory as gf
import pytest

from aim_run2_pdk import build_pdk
from aim_run2_pdk.config import load_config
from aim_run2_pdk.layer_map import find_lyp, load_layer_map

FAKE_LYP = """<?xml version="1.0" encoding="utf-8"?>
<layer-properties>
 <properties><name>GROUP</name><source>1/2@1</source>
  <group-members><name>AAA</name><source>11/3@1</source></group-members>
  <group-members><name>BBB</name><source>12/3@1</source></group-members>
 </properties>
 <properties><name>WILD</name><source>*/*@*</source></properties>
</layer-properties>
"""


def test_load_layer_map_skips_wildcards_and_reads_nested(tmp_path):
    p = tmp_path / "x.lyp"
    p.write_text(FAKE_LYP, encoding="utf-8")
    m = load_layer_map(p)
    assert m["AAA"] == (11, 3) and m["BBB"] == (12, 3)
    assert "WILD" not in m


def test_duplicate_name_with_different_source_is_error(tmp_path):
    p = tmp_path / "x.lyp"
    p.write_text(FAKE_LYP.replace("BBB", "AAA"), encoding="utf-8")
    with pytest.raises(ValueError):
        load_layer_map(p)


def test_activate_fake_pdk_builds_straight():
    mapping = {"WG": (11, 3), "HEATER": (12, 3), "VIA": (13, 3), "PAD": (14, 3)}
    build_pdk(mapping).activate()
    c = gf.components.straight(length=10, cross_section="waveguide")
    infos = {(i.layer, i.datatype) for i in c.kcl.layout.layer_infos()}
    assert (11, 3) in infos
    gf.gpdk.PDK.activate()


PDK_ROOT = load_config().get("AIM_PDK_ROOT")


@pytest.mark.skipif(not PDK_ROOT, reason="AIM_PDK_ROOT not set")
def test_real_lyp_has_needed_names():
    m = load_layer_map(find_lyp(PDK_ROOT))
    for name in ("ZNAM", "DIAM", "HMAM", "HVAM", "HLAM", "PAAM"):
        assert name in m
