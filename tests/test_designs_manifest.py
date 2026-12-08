"""The manifest written next to each design GDS: every label text in the GDS is in the manifest at its coupler, and vice versa."""

import csv
import importlib.util
import json
from pathlib import Path

import klayout.db as kdb
import pytest

from aim_run2_pdk import activate_pdk
from aim_run2_pdk.config import load_config

ROOT = Path(__file__).resolve().parent.parent / "designs"


def load(name):
    spec = importlib.util.spec_from_file_location(f"designs_{name}", ROOT / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def real_pdk():
    if not load_config().get("AIM_PDK_ROOT"):
        pytest.skip("AIM_PDK_ROOT not set")
    try:
        activate_pdk()
    except FileNotFoundError:
        pytest.skip("no local rules file")


def label_texts(gds):
    ly = kdb.Layout()
    ly.read(str(gds))
    top = ly.top_cell()
    top.flatten(True)
    out = []
    for li in ly.layer_indexes():
        for shape in top.shapes(li).each():
            if shape.is_text():
                out.append(
                    (shape.text_string, shape.text_pos.x * ly.dbu, shape.text_pos.y * ly.dbu)
                )
    return out


@pytest.mark.parametrize("name", ["zhu", "victor_torres"])
def test_labels_in_the_gds_and_the_manifest_agree(real_pdk, tmp_path, name):
    mod = load(name)
    paths = mod.main(tmp_path)
    for gds in paths:
        data = json.loads(gds.with_suffix(".manifest.json").read_text(encoding="utf8"))
        rows = data["ports"]
        with gds.with_suffix(".manifest.csv").open(encoding="utf8") as fh:
            assert len(list(csv.DictReader(fh))) == len(rows)
        texts = label_texts(gds)
        labelled = [r for r in rows if r["label"]]
        assert len(texts) == len(labelled)
        offset = next(iter(r["parameters"]["coupler"]["label_offset"]["value"] for r in rows))
        for text, x, y in texts:  # each text sits beside the coupler of exactly such a row
            assert any(
                r["label"] == text
                and abs(x - r["x_um"]) < 20
                and abs(y - r["y_um"] - offset) < 0.01
                for r in labelled
            )
        for r in labelled:  # and each labelled row has its text
            assert any(
                t == r["label"] and abs(x - r["x_um"]) < 20 and abs(y - r["y_um"] - offset) < 0.01
                for t, x, y in texts
            )
        assert {
            "label",
            "side",
            "bus",
            "port",
            "bus_role",
            "coupled_rings",
            "geometry_sha256",
            "parameters",
        } <= set(rows[0])
