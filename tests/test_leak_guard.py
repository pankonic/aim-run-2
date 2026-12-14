import subprocess
import tomllib

import pytest

from aim_run2_pdk.config import REPO_ROOT
from tests import leak_scan
from tests.leak_scan import find_leaks, scan_files
from tests.owner_tracked import is_owner_tracked

RULES = REPO_ROOT / ".local" / "rules.local.toml"
# CLAUDE.md is governance text that quotes the die area and rule names, so it is not scanned; every other tracked file is.
SKIP_FILES = ("uv.lock", "tests/leak_scan.py", "tests/test_leak_guard.py", "CLAUDE.md")


def test_scanner_negative_cases():
    nums = {0.41, 7.0, 3.0}
    assert find_leaks("min width 0.41 µm", nums)  # unit
    assert find_leaks("the enclosure is 7", nums)  # keyword
    assert find_leaks("GF999 value 7", nums)  # rule ID
    assert find_leaks("layers 12/34", set(), {(12, 34)})  # layer pair
    assert not find_leaks("tip width 0.2 µm", {0.2})  # owner value allowed with its unit
    assert not find_leaks(
        "end margin 100 µm", {100.0}
    )  # owner margin allowed only on a margin line
    assert find_leaks("enclosure 0.37", {0.37})  # decimal near keyword
    assert find_leaks("tip width 0.2 nm", {0.2})  # allowlist is unit-specific
    assert not find_leaks("n_g 3 and 2 items", nums)  # bare number, no context
    assert not find_leaks("gap 0.41 µm (Z p3)", nums)  # published citation exempt


def test_simulated_value_marker():
    nums = {7.0}
    assert not find_leaks(
        '"nr_bus_gap": 7.0,  # simulated value', nums, code=True
    )  # coincident number passes
    assert find_leaks(
        '"gap": 7.0,  # simulated value: the recommended spacing', nums, code=True
    )  # rule wording
    assert find_leaks(
        '"gap": 7.0,  # simulated value, minimum of the process', nums, code=True
    )  # rule wording
    assert find_leaks('"gap": 7.0,  # simulated value, rule GF999', nums, code=True)  # rule ID
    assert find_leaks('"nr_bus_gap": 7.0,', nums, code=True)  # unmarked line still fails


def test_html_comment_markers():
    nums = {7.0}
    for word in ("owner", "assumed", "published", "simulated"):
        assert not find_leaks(f"<p>gap 7.0 um <!-- {word} --></p>", nums)
    assert find_leaks("<p>gap 7.0 um <!-- simulated, minimum rule --></p>", nums)  # rule wording
    assert find_leaks("<p>gap 7.0 um <!-- guess --></p>", nums)  # other words do not exempt


def test_code_mode_flags_literals_but_not_indexing():
    nums = {7.0, 9.0}
    assert find_leaks("pad_size = 7", nums, code=True)  # assignment next to a keyword
    assert find_leaks("if width() <= 7:", nums, code=True)  # comparison
    # arithmetic with a bare literal next to a keyword (shapes copied from a real miss, numbers made up)
    assert find_leaks("y1 = y_pad - dx - patch_y / 2 - 7.0 if dx > 0 else y_pad", nums, code=True)
    assert find_leaks("y_pad = max(radius + ps / 2, y0 + dx + patch_y / 2 + 9.0)", nums, code=True)
    assert not find_leaks("x = min(7, y)", nums, code=True)  # builtin call, not the word 'min'
    assert not find_leaks("size = widths[7]", nums, code=True)  # indexing
    assert not find_leaks("for i in range(7):  # width loop", nums, code=True)  # range
    assert find_leaks("pad size 7", nums)  # prose still flagged


def test_allowlist_context_is_required(monkeypatch):
    monkeypatch.setattr(leak_scan, "ALLOW", [(7.0, "µm", "margin")])
    assert find_leaks("pad size 7 µm", {7.0})  # non-allowlisted value in rule context is caught
    assert not find_leaks("end margin 7 µm", {7.0})  # allowed only where the context matches


def test_temporary_file_with_rule_value_fails(tmp_path):
    (tmp_path / "note.md").write_text("The enclosure rule is 0.37 here.", encoding="utf-8")
    assert scan_files(tmp_path, ["note.md"], {0.37}) == {
        "note.md": [(1, "number near rule keyword or ID")]
    }
    (tmp_path / "ok.md").write_text("Tip width 0.2 µm (owner target).", encoding="utf-8")
    assert scan_files(tmp_path, ["ok.md"], {0.2}) == {}


@pytest.mark.skipif(not RULES.is_file(), reason="no .local/rules.local.toml (local foundry values)")
def test_no_foundry_numbers_in_tracked_files():
    data = tomllib.loads(RULES.read_text(encoding="utf-8"))
    numbers = {
        float(v) for k, t in data.items() if k not in ("layers", "assumed") for v in t.values()
    }
    pairs = {tuple(v) for v in data["layers"].values()}
    files = subprocess.run(
        ["git", "ls-files"], cwd=REPO_ROOT, capture_output=True, text=True, check=True
    ).stdout.splitlines()
    files = [
        f for f in files if not f.startswith(("out/", "archive/aim_run_2/out/")) and not is_owner_tracked(f)
    ]  # generated outputs under out/ and archive/aim_run_2/out/ and the foundry files under aim_run2_pdk/klayout/ (owner-authorized) are tracked
    bad = scan_files(REPO_ROOT, files, numbers, pairs, SKIP_FILES)
    assert not bad, bad
