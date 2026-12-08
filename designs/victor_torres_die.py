"""VICTOR_TORRES.gds: the development die with the Torres rows and two straight-throughs (never exported)."""

import json
from pathlib import Path

from designs import die

OUT = Path(__file__).resolve().parents[1] / "out" / "designs"


def main(out: Path = OUT) -> dict:
    from aim_run2_pdk import activate_pdk

    activate_pdk()
    report = die.build_die("VICTOR_TORRES", die.VT_DIE, out)
    (out / "VICTOR_TORRES_report.json").write_text(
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
    main()
