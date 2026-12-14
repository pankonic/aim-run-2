"""Python files carry no references to project process: those belong in ../development only.

Comments explaining why code does something, paper citations for values and the value-type labels
(published, simulated, assumed value, owner value, test value, placeholder) stay.
"""

import re
import subprocess
from pathlib import Path

from tests.owner_tracked import is_owner_tracked

ROOT = Path(__file__).resolve().parents[1]
THIS = "tests/test_no_process_refs.py"
PATTERNS = {
    "decision record": r"\bADR-?\d{3,4}\b",
    "milestone": r"\bM\d{2}\b",
    "task id": r"\bT-[A-Z]+-?\d*-?[A-Z]*\d+\b",
    "open decision": r"\bOD-\d+\b",
    "vault": r"\b(obsidian|vault)\b",
    "handoff": r"\bhand-?offs?\b",
    "owner directive": r"\bowner (directive|request|decision)\b",
    "advisor": r"\badvisor\b",
    "status file": r"\bSTATUS\.md\b",
}


def _python_files():
    out = subprocess.run(
        ["git", "ls-files", "-c", "-o", "--exclude-standard", "*.py"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    return [f for f in out if f != THIS and not is_owner_tracked(f)]


def test_python_files_have_no_process_references():
    hits = []
    for name in _python_files():
        for number, line in enumerate((ROOT / name).read_text(encoding="utf8").splitlines(), 1):
            for label, pattern in PATTERNS.items():
                if re.search(pattern, line, re.IGNORECASE):
                    hits.append(f"{name}:{number}: {label}")
    assert not hits, "process references in code (move them to ../development):\n" + "\n".join(
        hits
    )
