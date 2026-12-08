import re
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
        if p.endswith(("uv.lock", "test_repo_guard.py")):
            continue
        try:
            text = (REPO_ROOT / p).read_text(encoding="utf-8")
        except UnicodeDecodeError, OSError:
            continue
        if any(m in text for m in ABS_PATH_MARKERS):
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
    except subprocess.CalledProcessError, FileNotFoundError:
        pytest.skip("not a git repository or git unavailable")
    bad = [e.strip().splitlines()[0] for e in out.split("\x00") if FORBIDDEN_ATTRIBUTION.search(e)]
    assert not bad, f"{len(bad)} commit(s) with AI attribution"


def test_attribution_pattern_catches_samples_and_spares_claude_md():
    assert FORBIDDEN_ATTRIBUTION.search("Co-Authored-By: someone")
    assert FORBIDDEN_ATTRIBUTION.search("noreply@anthropic.com")
    assert FORBIDDEN_ATTRIBUTION.search("written by Claude")
    assert not FORBIDDEN_ATTRIBUTION.search("rename CLAUDE(1).md to CLAUDE.md")
