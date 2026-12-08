"""layout/ holds design values only in defaults.py .

Allowed: rule values through constraints.py, the implementation constants below (reviewed),
and unit conversions. Adding to ALLOWED_CONSTANTS needs review.
"""

import ast
from pathlib import Path

import pytest

LAYOUT = Path(__file__).resolve().parents[1] / "layout"
ALLOWED_CONSTANTS = {  # name -> why it is not a design choice
    "END_POINT": "an arc of n segments has n + 1 points",
    "MIN_POINTS": "fewest points on a curved section",
    "PROBE_POINTS": "points of a throw-away bend used to measure its length",
    "GRID_TOLERANCE": "grid steps of slack when comparing distances after snapping",
    "BEND_P": "share of the transition bend that is an Euler spiral (gdsfactory default)",
    "FEWEST": "smallest array count",
    "DIGITS": "metadata rounding",
    "MEASURE_STEPS": "grid steps of slack when re-measuring a distance on snapped polygons",
    "SLACK_STEPS": "grid steps of slack on a computed heater offset after snapping",
    "PLACED_STEPS": "grid steps of tolerance on a computed, snapped ring centre",
}
FILES = sorted(
    p for p in LAYOUT.glob("*.py") if p.name != "defaults.py"
)  # defaults.py is the one place for values
LABELS = ("published", "simulated", "owner", "assumed", "placeholder", "test")


def _is_number(node):
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        node = node.operand
    return (
        isinstance(node, ast.Constant)
        and isinstance(node.value, (int, float))
        and not isinstance(node.value, bool)
    )


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.name)
def test_no_numeric_defaults(path):
    bad = []
    for fn in ast.walk(ast.parse(path.read_text(encoding="utf8"))):
        if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            defaults = [*fn.args.defaults, *[d for d in fn.args.kw_defaults if d is not None]]
            bad += [f"{fn.name} line {d.lineno}" for d in defaults if _is_number(d)]
    assert not bad, f"numeric default arguments in {path.name}: {bad}"


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.name)
def test_no_numeric_module_constants(path):
    bad = []
    for node in ast.parse(path.read_text(encoding="utf8")).body:
        targets = (
            node.targets
            if isinstance(node, ast.Assign)
            else [node.target]
            if isinstance(node, ast.AnnAssign)
            else []
        )
        value = getattr(node, "value", None)
        if value is None:
            continue
        has_number = any(_is_number(n) for n in ast.walk(value))
        for t in targets:
            if isinstance(t, ast.Name) and has_number and t.id not in ALLOWED_CONSTANTS:
                bad.append(f"{t.id} line {node.lineno}")
    assert not bad, (
        f"numeric module constants in {path.name} (not in the reviewed allow-list): {bad}"
    )


def test_defaults_values_are_labeled():
    """Every numeric entry of defaults.py says where the value comes from."""
    unlabeled = []
    for i, line in enumerate((LAYOUT / "defaults.py").read_text(encoding="utf8").splitlines(), 1):
        code, _, comment = line.partition("#")
        is_entry = ":" in code and any(ch.isdigit() for ch in code) and code.startswith("    ")
        if is_entry and not any(label in comment for label in LABELS):
            unlabeled.append(i)
    assert not unlabeled, f"defaults.py entries without a value label: {unlabeled}"
