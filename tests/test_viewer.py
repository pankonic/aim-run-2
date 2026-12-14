from pathlib import Path

import pytest

import main
from aim_run2_pdk import viewer


def test_build_command_without_report(tmp_path):
    gds = tmp_path / "a.gds"
    cmd = viewer.build_command("klayout", gds, "p.lyp", "m.rb")
    assert cmd == ["klayout", "-l", "p.lyp", str(gds.resolve()), "-rr", "m.rb"]


def test_build_command_report_follows_layout(tmp_path):
    gds, db = tmp_path / "a.gds", tmp_path / "a.drc.lyrdb"
    cmd = viewer.build_command("klayout", gds, "p.lyp", "m.rb", db)
    assert cmd.index("-m") == cmd.index(str(gds.resolve())) + 1
    assert cmd[cmd.index("-m") + 1] == str(db.resolve())
    assert cmd[-2:] == ["-rr", "m.rb"]


def test_report_path_next_to_gds(tmp_path):
    assert viewer.drc_report_path(tmp_path / "die.gds") == tmp_path / "die.drc.lyrdb"


def test_missing_klayout_is_an_error(tmp_path):
    with pytest.raises(FileNotFoundError, match="KLAYOUT_EXE"):
        viewer.klayout_executable({})
    with pytest.raises(FileNotFoundError, match="KLAYOUT_EXE"):
        viewer.klayout_executable({"KLAYOUT_EXE": str(tmp_path / "none.exe")})


def test_view_missing_gds_and_exe(tmp_path):
    with pytest.raises(FileNotFoundError, match="GDS"):
        viewer.view(tmp_path / "none.gds", config={})
    gds = tmp_path / "a.gds"
    gds.write_bytes(b"")
    with pytest.raises(FileNotFoundError, match="KLAYOUT_EXE"):
        viewer.view(gds, config={})


def test_macro_sets_hierarchy_and_zoom():
    assert "max_hier" in viewer.STARTUP_MACRO and "zoom_fit" in viewer.STARTUP_MACRO


def test_view_subcommand_parsing():
    a = main.build_parser().parse_args(["view", "x.gds", "--drc"])
    assert (a.command, a.gds, a.drc) == ("view", "x.gds", True)
    assert main.build_parser().parse_args(["view", "x.gds"]).drc is False


def test_view_cli_reports_missing_file(tmp_path, monkeypatch):
    monkeypatch.setattr("sys.argv", ["main.py", "view", str(tmp_path / "none.gds")])
    with pytest.raises(SystemExit) as e:
        main.main()
    assert "GDS not found" in str(e.value)


@pytest.mark.parametrize("script", ["zhu.py", "victor_torres.py"])
def test_the_die_scripts_offer_a_view_option(script):
    text = (Path(__file__).resolve().parents[1] / "dies" / script).read_text(encoding="utf-8")
    assert '"--view" in sys.argv' in text and "aim_run2_pdk.viewer import view" in text
