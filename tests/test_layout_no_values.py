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
    "EXTRA_START": "first outward move of the lead columns in the clearance search (search parameter)",
    "EXTRA_LIMIT": "largest outward move tried in the clearance search (search parameter)",
    "EXTRA_BISECTIONS": "bisection steps refining the clearance search (search parameter)",
    "DECK_ANGLE_LIMIT": "angle limit the official deck applies to its heater-metal space check (degrees)",
    "GROWTH": "doubling factor of the clearance search (search parameter)",
    "NO_SHIFT": "zero outward move of the lead columns (straight leads)",
    "LEG_EPS": "floating-point slack when comparing leg lengths",
    "LEG_PITCHES": "column pitches between the four vertical legs in the gap between two devices (structural)",
    "ROUNDING_EPS": "floating-point slack when comparing distances",
    "MEASURE_STEPS": "grid steps of slack when re-measuring a distance on snapped polygons",
    "SLACK_STEPS": "grid steps of slack on a computed heater offset after snapping",
    "CONFIGS": "location of the config folder (index of the parent folder), not a design value",
    "ONE_BUS_LEGS": "column pitches between the vertical legs next to a one-bus device (structural)",
    "HEIGHT_SLACK": "floating-point slack when comparing the stack height with the die height",
    "DIAGONAL": "neighbouring routes at a 45 degree corner are offset along the diagonal (square root of two)",
    "TEXT_ROWS": "printed characters are five pixels high (property of the text font)",
    "TORRES_DUAL": "port structure of a device family (which buses, how many parts), not a design choice",
    "ZHU_DUAL": "port structure of a device family (which buses, how many parts), not a design choice",
    "ONE_PITCH": "one slot pitch, as a count of pitches (structural)",
    "ROUND_SLACK": "floating-point slack when rounding up to a slot line",
    "MAX_RECORD_BYTES": "a GDS record length is a signed 16-bit field in some readers (format property)",
    "VERTEX_LIMIT": "vertices per polygon record, chosen so a record stays below the format limit",
    "PLACED_STEPS": "grid steps of tolerance on a computed, snapped ring centre",
}
BODY_ALLOWED = {
    0,
    1,
    2,
    0.5,
    -1,
    90,
    180,
    360,
}  # structure and degree conversions, not design choices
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


def _body_hits(tree) -> list[str]:
    bad = []
    for fn in ast.walk(tree):
        if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        in_defaults = {
            id(n)
            for d in [*fn.args.defaults, *[x for x in fn.args.kw_defaults if x is not None]]
            for n in ast.walk(d)
        }
        for node in ast.walk(fn):
            if (
                isinstance(node, ast.Constant)
                and _is_number(node)
                and id(node) not in in_defaults
                and node.value not in BODY_ALLOWED
            ):
                bad.append(f"{fn.name} line {node.lineno}: {node.value}")
    return bad


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.name)
def test_no_design_numbers_inside_function_bodies(path):
    """A number in a function body is a hidden design value unless it is structural: 0, 1, 2, 0.5, -1 or a degree conversion."""
    bad = _body_hits(ast.parse(path.read_text(encoding="utf8")))
    assert not bad, f"numeric literals in function bodies of {path.name}: {sorted(set(bad))}"


def test_body_scan_finds_a_hidden_design_number():
    source = (
        "def f(a, k=7.0):"
        + chr(10)
        + "    x = a * 40.0"
        + chr(10)
        + "    return x + 2 - 0.5"
        + chr(10)
    )
    tree = ast.parse(source)
    assert _body_hits(tree) == ["f line 2: 40.0"]
