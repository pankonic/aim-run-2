import subprocess

import pytest

from layout.config import REPO_ROOT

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
# ADVISOR-owned records, committed unchanged; they name the markers or the parent folder in prose.
ABS_PATH_ALLOWLIST = {
    "docs/development/decisions/ADR-0001-governance-and-coordination.md",
    "docs/development/tasks/T-M00-E1.md",
}
ABS_PATH_MARKERS = ("D:\\", "D:/", "C:\\Users", "C:/Users")


def _tracked() -> list[str]:
    try:
        r = subprocess.run(
            ["git", "ls-files"], cwd=REPO_ROOT, capture_output=True, text=True, check=True
        )
    except subprocess.CalledProcessError, FileNotFoundError:
        pytest.skip("not a git repository or git unavailable")
    return [p for p in r.stdout.splitlines() if p]


def test_no_forbidden_extensions():
    bad = [p for p in _tracked() if any(p.lower().endswith(e) for e in FORBIDDEN)]
    assert not bad, bad


def test_no_forbidden_names():
    bad = [p for p in _tracked() if p.startswith((".local/", "out/")) or p == "config.local.toml"]
    assert not bad, bad


def test_no_absolute_local_paths():
    hits = []
    for p in _tracked():
        if p in ABS_PATH_ALLOWLIST or p.endswith(("uv.lock", "test_repo_guard.py")):
            continue
        try:
            text = (REPO_ROOT / p).read_text(encoding="utf-8")
        except UnicodeDecodeError, OSError:
            continue
        if any(m in text for m in ABS_PATH_MARKERS):
            hits.append(p)
    assert not hits, hits
