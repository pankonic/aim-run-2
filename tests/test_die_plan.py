"""Row planning for a die on made-up pitches: every family appears, the authors stay balanced, height and slots are respected."""

from designs import die

TABLE = {  # test value: row pitch by device count
    "torres_dev1": {1: 700.0, 2: 800.0, 3: 1000.0, 4: 1200.0, 5: 1400.0, 6: 1600.0},
    "torres_dev2": {1: 1100.0, 2: 1200.0, 3: 1250.0, 4: 1300.0},
    "zhu_dev2": {1: 700.0, 2: 800.0, 3: 1000.0, 4: 1200.0},
    "zhu_dev3": {1: 700.0, 2: 800.0, 3: 1000.0, 4: 1200.0},
}
VARIANT = {
    "order": ["torres_dev1", "zhu_dev2", "torres_dev2", "zhu_dev3"],
    "test_band": True,
    "lines": 0,
}


def heights(rows):
    return sum(TABLE[r["family"]][r["n"]] + die.BLOCK_SEPARATION + die.SLOT_PITCH for r in rows)


def counts(rows):
    out = {"torres": 0, "zhu": 0}
    for r in rows:
        out[r["family"].split("_")[0]] += r["n"]
    return out


def test_every_family_is_planned_when_the_height_allows():
    rows = die.plan(VARIANT, TABLE, 5200.0, 60)  # test value
    assert {r["family"] for r in rows} == set(TABLE)
    assert heights(rows) <= 5200.0


def test_authors_are_balanced_when_rows_shrink():
    rows = die.plan(VARIANT, TABLE, 4300.0, 60)  # test value: the largest rows do not fit
    c = counts(rows)
    assert abs(c["torres"] - c["zhu"]) <= 1


def test_slot_budget_is_respected():
    rows = die.plan(VARIANT, TABLE, 9000.0, 20)  # test value: few slots
    assert sum(2 * r["n"] for r in rows) <= 20  # test value


def test_nothing_fits_returns_no_rows():
    assert die.plan(VARIANT, TABLE, 100.0, 60) == []  # test value
