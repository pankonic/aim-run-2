import re
import subprocess
from pathlib import Path

import pytest

from aim_run2_pdk.config import REPO_ROOT
from tests.owner_tracked import FOUNDRY_KLAYOUT, is_owner_tracked

FORBIDDEN = {
    ".gds",
    ".oas",
    ".lyp",
    ".lyt",
    ".drc",
    ".lydrc",
    ".lym",
    ".lyrdb",
    ".rdb",
    ".pdf",
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".log",
    ".pem",
    ".key",
    ".pptx",
}
ABS_PATH_MARKERS = ("D:\\", "D:/", "C:\\Users", "C:/Users")
LOCAL_PATH = re.compile(r"(?<![A-Za-z0-9])[A-Za-z]:[\\/]|[\\/]Users[\\/]|AppData|OneDrive")


def _tracked() -> list[str]:
    try:
        r = subprocess.run(
            ["git", "ls-files"], cwd=REPO_ROOT, capture_output=True, text=True, check=True
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        pytest.skip("not a git repository or git unavailable")
    return [p for p in r.stdout.splitlines() if p]


def test_no_forbidden_extensions():
    """Generated outputs under out/ are tracked; these extensions stay forbidden everywhere else."""
    bad = [
        p
        for p in _tracked()
        if not p.startswith(("out/", ARCHIVE_OUT, PARAMETERS_PDF)) and not is_owner_tracked(p)
        and any(p.lower().endswith(e) for e in FORBIDDEN)
    ]
    assert not bad, bad


def test_no_forbidden_names():
    bad = [
        p
        for p in _tracked()
        if (p.startswith(".local/") and not is_owner_tracked(p)) or p == "config.local.toml"
    ]
    assert not bad, bad


ARCHIVE_OUT = "archive/aim_run_2/out/"  # archived generated outputs of the retired die (same rule as out/)
PARAMETERS_PDF = "docs/parameters/AIM_Run2_parameters.pdf"  # the one tracked PDF: parameters and decisions of the dies
FOUNDRY_DIR = FOUNDRY_KLAYOUT  # the folder where the owner-authorized foundry KLayout files are tracked
PDK_ORIGINALS = (
    "DRC_AIM_",
    "frame_50mm2",
    "AIM_ThickSiN_PDK",
    "SiN_PIC_Frame",
    "rule_selector",
    "switch_default",
    "export_for_fabrication",
)


def is_pdk_original(p: str) -> bool:
    """True for a path that looks like a foundry original, wherever it sits (the foundry folder is exempted by the callers)."""
    return (
        (p.startswith(".local/") and not is_owner_tracked(p))
        or (Path(p).suffix.lower() in {".drc", ".lydrc", ".lyp", ".lyt", ".lym"})
        or (
            not p.startswith(("out/", ARCHIVE_OUT, "docs/", "tests/"))
            and any(k in Path(p).name for k in PDK_ORIGINALS)
        )
        or Path(p).name
        in {"frame_50mm2.gds", "DRC_AIM_DECK.drc", "rule_selector.drc", "switch_default.drc"}
    )


def test_no_pdk_original_is_tracked():
    """Deck, frame file, layer properties, technology file and macros stay outside Git, except in the owner-authorized foundry folder."""
    bad = [p for p in _tracked() if not is_owner_tracked(p) and is_pdk_original(p)]
    assert not bad, bad


def test_pdk_original_outside_the_foundry_folder_still_fails():
    assert is_pdk_original("layout/DRC_AIM_DECK.drc")
    assert is_pdk_original("aim_run2_pdk/frame_50mm2.gds")
    assert is_pdk_original("aim_run2_pdk/klayout_copy/AIM_ThickSiN_PDK.lyp")
    assert is_pdk_original("elsewhere/AIM_ThickSiN_PDK.lyt")


def test_owner_tracked_paths_are_exactly_the_authorized_ones():
    for p in (
        ".local/rules.local.toml",
        ".local/sim/run.m",
        "build/gds/a.gds",
        "aim_run2_pdk/foundry_docs/x.pdf",
        "aim_run2_pdk/klayout/x.lyp",
    ):
        assert is_owner_tracked(p), p
    for p in (
        ".local/other.toml",
        ".local/rules.local.toml.bak",
        ".local/simulation/x",
        "build/log/x.log",
        "build/gds",
        "aim_run2_pdk/foundry_docs_copy/x",
        "docs/foundry_docs/x.pdf",
        "config.local.toml",
    ):
        assert not is_owner_tracked(p), p


def test_tracked_files_under_local_and_build_are_only_the_authorized_ones():
    bad = [p for p in _tracked() if p.startswith((".local/", "build/")) and not is_owner_tracked(p)]
    assert not bad, bad


def test_no_python_cache_is_tracked():
    assert not [p for p in _tracked() if "__pycache__" in p or p.endswith(".pyc")]


def test_no_absolute_local_paths():
    hits = []
    for p in _tracked():
        if p.endswith(("uv.lock", "test_repo_guard.py")) or is_owner_tracked(p):
            continue
        try:
            text = (REPO_ROOT / p).read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if any(m in text for m in ABS_PATH_MARKERS):
            hits.append(p)
    assert not hits, hits


def test_local_path_pattern_catches_samples():
    assert LOCAL_PATH.search("script='C:\\Users\\x\\run.drc'")
    assert LOCAL_PATH.search("see D:/work/file")
    assert LOCAL_PATH.search("/home/Users/x") and LOCAL_PATH.search("AppData")
    assert not LOCAL_PATH.search("http://example.org and drc: deck='x.lydrc'")


def test_no_tracked_text_file_holds_a_local_path():
    """Every tracked text file, out/ included, is free of drive-letter paths, user folders, AppData and OneDrive."""
    hits = []
    for p in _tracked():
        if p.endswith(("uv.lock", "test_repo_guard.py")) or is_owner_tracked(p):
            continue
        try:
            text = (REPO_ROOT / p).read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if LOCAL_PATH.search(text):
            hits.append(p)
    assert not hits, hits


FORBIDDEN_ATTRIBUTION = re.compile(
    r"anthropic|co-authored-by|claude(?!\.md|\(1\)\.md)", re.IGNORECASE
)


def test_no_ai_attribution_in_commit_history():
    """Owner rule: no commit author, committer or message may name an AI tool or carry a co-author trailer."""
    try:
        out = subprocess.run(
            ["git", "log", "--format=%an <%ae>%n%cn <%ce>%n%B%x00"],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    except (subprocess.CalledProcessError, FileNotFoundError):
        pytest.skip("not a git repository or git unavailable")
    bad = [e.strip().splitlines()[0] for e in out.split("\x00") if FORBIDDEN_ATTRIBUTION.search(e)]
    assert not bad, f"{len(bad)} commit(s) with AI attribution"


def test_attribution_pattern_catches_samples_and_spares_claude_md():
    assert FORBIDDEN_ATTRIBUTION.search("Co-Authored-By: someone")
    assert FORBIDDEN_ATTRIBUTION.search("noreply@anthropic.com")
    assert FORBIDDEN_ATTRIBUTION.search("written by Claude")
    assert not FORBIDDEN_ATTRIBUTION.search("rename CLAUDE(1).md to CLAUDE.md")


GFPLUS_IMPORT = re.compile(r"^\s*(?:import|from)\s+(?:gdsfactoryplus|gfp)\b", re.MULTILINE)
SIMULATION_IMPORT = re.compile(
    r"^\s*(?:import|from)\s+(?:jax|sax)\b", re.MULTILINE
)  # allowed in analysis/ only
CREDENTIAL = re.compile(r"://[^/\s]+:[^/\s]+@|eyJ[A-Za-z0-9_-]{10,}|api[_-]?key", re.IGNORECASE)
OUR_CODE = ("layout", "aim_run2_pdk", "dies", "configs", "tests", "main.py", "analysis")
NO_SIMULATION_CODE = (
    "layout",
    "aim_run2_pdk",
    "dies",
    "configs",
    "tests",
    "main.py",
)  # everything except analysis/


def test_our_code_does_not_import_gdsfactoryplus_and_only_analysis_imports_sax_or_jax():
    """GF+ manages entries in pyproject.toml; this project's code must not depend on them. Simulation libraries stay in analysis/."""
    bad = []
    for path in _tracked():
        if (
            path.endswith("test_repo_guard.py")
            or not path.endswith(".py")
            or not path.startswith(OUR_CODE)
        ):
            continue
        text = (REPO_ROOT / path).read_text(encoding="utf-8")
        if GFPLUS_IMPORT.search(text) or (
            path.startswith(NO_SIMULATION_CODE) and SIMULATION_IMPORT.search(text)
        ):
            bad.append(path)
    assert not bad, bad


def test_import_patterns_find_their_targets():
    assert SIMULATION_IMPORT.search("import sax")
    assert SIMULATION_IMPORT.search("from jax import numpy")
    assert not SIMULATION_IMPORT.search("import saxophone")
    assert GFPLUS_IMPORT.search("import gdsfactoryplus as gfp")
    assert not GFPLUS_IMPORT.search("from jax import numpy")


@pytest.mark.parametrize("name", ["pyproject.toml", "uv.lock"])
def test_project_files_hold_no_credentials(name):
    text = (REPO_ROOT / name).read_text(encoding="utf-8")
    assert not CREDENTIAL.search(text)


def test_credential_pattern_catches_samples():
    assert CREDENTIAL.search("https://user:secret@example.org/simple")
    assert CREDENTIAL.search("token = eyJhbGciOiJIUzI1NiJ9")
    assert CREDENTIAL.search("API_KEY = abc")
    assert not CREDENTIAL.search("https://pypi.org/simple")
