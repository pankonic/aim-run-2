"""AIM_RUN_2.gds: the submission die (balanced mix of both papers' devices): device rows below, test band at the top.

Run: `uv run python designs/aim_run_2.py` wrote AIM_RUN_2.gds and its manifest (now in archive/aim_run_2/out/).
"""

import json
from pathlib import Path

from designs import die
from designs.rows import VALUES
from layout.configfile import load, plain

OUT = Path(__file__).resolve().parents[1] / "out" / "designs"

_DIES = load("aim_run_2")["dies"]
ROUTED_SLOT_PITCH = VALUES["routed_slot_pitch"]  # facet pitch of AIM_RUN_2_V1_ROUTED: set in configs/aim_run_2.toml
DIE = plain(_DIES["AIM_RUN_2"])
DIE_WITH_REFERENCE = plain(_DIES["AIM_RUN_2_with_reference"])  # does not fit the die height with the full test band
_ROUTED = plain(_DIES["AIM_RUN_2_V1_ROUTED"])
DIE_ROUTED = {  # `uv run python designs/aim_run_2.py routed`
    "rows": _ROUTED["rows"],
    "test": _ROUTED["test"],
    "routed": _ROUTED["routed"],
    "pitch": ROUTED_SLOT_PITCH,
    "label_records": _ROUTED["label_records"],
}


def main(out: Path = OUT, variant: str = "") -> dict:
    from aim_run2_pdk import activate_pdk

    activate_pdk()
    spec, name = {
        "with_reference": (DIE_WITH_REFERENCE, "AIM_RUN_2_with_reference"),
        "routed": (DIE_ROUTED, "AIM_RUN_2_V1_ROUTED"),
    }.get(variant, (DIE, "AIM_RUN_2"))
    report = die.build_die(name, spec, out)
    (out / f"{name}_report.json").write_text(
        json.dumps({k: v for k, v in report.items() if k != "labels"}, indent=1), encoding="utf8"
    )
    print(
        report["name"],
        report["placed_per_family"],
        "slots",
        report["slots_per_side"],
        report["check"],
    )
    return report


if __name__ == "__main__":
    import sys

    main(variant=sys.argv[1] if len(sys.argv) > 1 else "")
