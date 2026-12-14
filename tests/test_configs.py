"""The design-value files in configs/: every value line has a source comment, "pdk" reads as None, and no key is unknown."""

import inspect
import re
from pathlib import Path

import pytest

import configs
from configs import load
from layout import defaults
from layout.victor_torres import create_victor_torres_device
from layout.zhu import create_zhu_device

ROOT = Path(__file__).resolve().parents[1]
NAMES = sorted(p.stem for p in configs.CONFIGS.glob("*.toml"))
DIE_KEYS = {"rows", "pitch", "routed", "label_records", "route_radius", "route_stub", "edge_taper"}
DIE_SHARED_KEYS = {
    "die_width",
    "die_height",
    "slot_pitch",
    "end_margin",
    "route_grid",
    "gap_margin",
    "label_clear",
    "block_separation",
    "probe_keepout",
    "route_radius",
    "route_stub",
    "route_clearance",
    "route_fan_margin",
    "simplify",
    "snap_margin",
    "text_zone",
}
VALUE_LINE = re.compile(r"^\s*[A-Za-z_][A-Za-z_0-9]*\s*=")
QUOTED = re.compile(r'"[^"]*"')


def lines_without_source(text: str) -> list[str]:
    """Value lines (`name = value`) that carry no `# source` comment; `extends` lines are structure, not values."""
    bad = []
    for line in text.splitlines():
        if not VALUE_LINE.match(line) or line.lstrip().startswith("extends"):
            continue
        comment = QUOTED.sub('""', line).partition("#")[2].strip()
        if not comment:
            bad.append(line.strip())
    return bad


def sources(*files: str) -> str:
    return "\n".join((ROOT / f).read_text(encoding="utf-8") for f in files)


def test_the_expected_files_exist():
    assert NAMES == ["defaults", "victor_torres", "zhu"]


@pytest.mark.parametrize("name", NAMES)
def test_every_value_line_has_a_source_comment(name):
    text = (configs.CONFIGS / f"{name}.toml").read_text(encoding="utf-8")
    assert sum(1 for line in text.splitlines() if VALUE_LINE.match(line)) > 0
    assert not lines_without_source(text)


def test_a_value_line_without_a_source_is_found():
    found = lines_without_source("a = 1\nb = 2  # assumed: x\nc = [1, 2]  #\n")
    assert found == ["a = 1", "c = [1, 2]  #"]
    assert lines_without_source('d = "#"  # owner: x\n[t]  # a table\n') == []


def write(tmp_path, monkeypatch, text: str):
    (tmp_path / "t.toml").write_text(text, encoding="utf-8")
    monkeypatch.setattr(configs, "CONFIGS", tmp_path)
    return load("t")


def test_pdk_reads_as_none_and_lists_as_tuples(tmp_path, monkeypatch):
    text = '[g]\nx = "pdk"  # read from the PDK\ny = [1, [2, 3]]  # test value\n'
    assert write(tmp_path, monkeypatch, text) == {"g": {"x": None, "y": (1, (2, 3))}}


def test_extends_keeps_the_order_and_changes_only_what_is_listed(tmp_path, monkeypatch):
    text = "[g.a]\nx = 1  # test value\ny = 2  # test value\n[g.b]\nextends = 'a'\nx = 3  # test value\n"
    group = write(tmp_path, monkeypatch, text)["g"]
    assert list(group["b"]) == ["x", "y"] and group["b"] == {"x": 3, "y": 2}
    with pytest.raises(ValueError):
        write(tmp_path, monkeypatch, "[g.b]\nextends = 'a'\n")


@pytest.mark.parametrize(
    ("name", "factory", "names"),
    [
        ("zhu", create_zhu_device, defaults.ZHU_NAMES),
        ("victor_torres", create_victor_torres_device, defaults.TORRES_NAMES),
    ],
)
def test_design_keys_are_arguments_of_the_factory_or_information(name, factory, names):
    known = set(inspect.signature(factory).parameters)
    for design in [d for d in ("design1", "design2") if d in load(name)]:
        table = load(name)[design]
        assert set(defaults.arguments(table, names)) <= known, design
        assert {k for k in table if k not in names and k not in known} <= set(defaults.INFORMATION_KEYS)
        assert all(isinstance(v, (int, float, str, bool, type(None))) for v in table.values())  # single values, no lists


@pytest.mark.parametrize("name", ["zhu", "victor_torres"])
def test_die_keys_are_known(name):
    assert set(load(name)["die"]) <= DIE_KEYS
    assert {"rows", "pitch", "routed"} <= set(load(name)["die"])


def test_shared_die_keys_are_known():
    assert set(load("defaults")["die"]) == DIE_SHARED_KEYS


@pytest.mark.parametrize(
    ("name", "table", "files"),
    [
        ("defaults", "coupler", ("layout/settings.py",)),
        ("defaults", "heater", ("layout/settings.py",)),
        ("defaults", "bus", ("layout/settings.py",)),
        ("defaults", "crossing", ("layout/settings.py",)),
        ("defaults", "resonator", ("layout/resonator.py",)),
        ("defaults", "pulley_coupler", ("layout/couplers.py",)),
        ("defaults", "edge_coupler", ("layout/couplers.py", "layout/rows.py", "layout/assembly.py")),
        ("defaults", "ring_heater", ("layout/heaters.py",)),
        ("zhu", "bus", ("layout/settings.py",)),
        ("victor_torres", "bus", ("layout/settings.py",)),
    ],
)
def test_every_key_is_read_by_the_code(name, table, files):
    text = sources(*files)
    unknown = [k for k in load(name)[table] if k not in text]
    assert not unknown, unknown


def test_the_sweep_keys_are_read_by_the_design_scripts():
    for name, script in (("zhu", "dies/zhu.py"), ("victor_torres", "dies/victor_torres.py")):
        text = sources(script)
        for key in load(name)["sweep"]:
            assert re.sub(r"_design\d$", "", key) in text, key
