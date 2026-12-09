"""AIM_RUN_2.gds: the submission die (balanced mix of both papers' devices): device rows below, test band at the top.

Run: `uv run python designs/aim_run_2.py` writes `out/designs/AIM_RUN_2.gds` and its manifest.
"""

import json
from pathlib import Path

from designs import die

OUT = Path(__file__).resolve().parents[1] / "out" / "designs"

# Rows bottom to top as (family, devices): Torres rows together, Zhu rows together; the test band (ring rows and lines) goes above the rows.
DIE = {
    "rows": [
        ("torres_dev1", 5),
        ("torres_dev2", 4),
        ("zhu_dev2", 4),
        ("zhu_dev3", 4),
    ],  # assumed value: devices per row
    "test": "band",
}
# The paper's one-bus Torres Device 1 (the published topology) as a row next to the other Torres rows. With the full test band it does not fit the
# die height; `uv run python designs/aim_run_2.py with_reference` builds this variant for a comparison.
DIE_WITH_REFERENCE = {
    "rows": [
        ("torres_dev1", 5),
        ("torres_dev1_ref", 5),
        ("torres_dev2", 4),
        ("zhu_dev2", 4),
        ("zhu_dev3", 4),
    ],  # assumed value: devices per row
    "test": "band",
}

ROUTED_SLOT_PITCH = (
    26.0  # owner value: facet pitch of AIM_RUN_2_V1_ROUTED (um); 127.0 for a standard fiber array
)
# The routed alternate: the V1 devices plus the one-bus Torres reference row (it fits at this pitch) and the same test band, routed as bundles (the device nearest a facet goes straight into its coupler, every
# other route has two bends) at the facet pitch above. `uv run python designs/aim_run_2.py routed` builds `AIM_RUN_2_V1_ROUTED.gds`.
DIE_ROUTED = {**DIE_WITH_REFERENCE, "routed": True, "pitch": ROUTED_SLOT_PITCH}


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
