"""Slide generator: label words, text-fit estimate, and (when the generated files exist) the deck checks."""

import pytest

from designs import slides


def test_tag_finds_label_words():
    assert slides.tag("published: H Methods PDF p9") == "published"
    assert slides.tag("simulated: FEM pulley scan") == "simulated"
    assert slides.tag("assumed") == "assumed"
    assert slides.tag("owner: pulley for both") == "owner"
    assert slides.tag("") == "design"


def test_tag_uses_the_leading_word_not_a_later_mention():
    assert slides.tag("simulated: gap for published Qe at the film thickness") == "simulated"
    assert slides.tag("published: H Methods PDF p9") == "published"
    assert slides.tag("simulated: FEM pulley scan: wrap reaches the published Qe") == "simulated"
    assert slides.tag("generated from the simulated table") == "simulated"


def test_coupling_dimensions_on_the_device_slide_read_simulated():
    import pytest

    try:
        slides.activate_pdk()
    except (RuntimeError, FileNotFoundError):
        pytest.skip("local PDK missing")
    for family in ("torres_dev1", "torres_dev2", "zhu_dev2", "zhu_dev3"):
        lines = slides.family_parameters(family)
        gaps = [line for line in lines if "bus gap" in line or "bus gaps" in line]
        assert gaps and all("(simulated)" in line and "(published)" not in line for line in gaps), (
            family,
            gaps,
        )


def test_row_height_grows_with_text():
    widths = [1.0, 2.0]
    short = slides.row_height(["a", "b"], widths)
    long = slides.row_height(["a" * 80, "b"], widths)
    assert long > short


def test_cell_lines_counts_explicit_breaks():
    assert slides.cell_lines("a\nb\nc", 3.0) == 3


def test_every_test_structure_has_a_description():
    pytest.importorskip("aim_run2_pdk")
    try:
        rows = slides.test_rows()
    except (RuntimeError, FileNotFoundError, ValueError) as err:
        pytest.skip(f"local PDK setup missing: {err}")
    assert len(rows) == 17  # header plus 16 structures: 10 rings and 6 lines


def test_deck_checks_when_dies_exist(tmp_path):
    needed = [
        slides.DESIGNS / f"{slides.DIE}.gds",
        slides.DESIGNS / f"{slides.DIE}.verification.json",
    ]
    if not all(p.exists() for p in needed) or not list(slides.ANALYSIS.glob("*_summary.csv")):
        pytest.skip("generated dies or analysis results missing")
    out = slides.build(tmp_path / "deck.pptx")
    result = slides.check(out)
    assert result["slides"] == 4
    assert result["pictures"] == 5
    assert result["problems"] == []
