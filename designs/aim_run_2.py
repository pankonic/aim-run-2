"""AIM_RUN_2_V1 (balanced) and AIM_RUN_2_V2 (100 GHz focus): test band at the top, device rows below.

Run: `uv run python designs/aim_run_2.py` writes `out/designs/AIM_RUN_2_V1.gds`, `AIM_RUN_2_V2.gds` and their manifests.
"""

import json
from pathlib import Path

from designs import die

OUT = Path(__file__).resolve().parents[1] / "out" / "designs"


def main(out: Path = OUT) -> list[dict]:
    from aim_run2_pdk import activate_pdk

    activate_pdk()
    reports = [
        die.build_die("AIM_RUN_2_V1", die.V1, out),
        die.build_die("AIM_RUN_2_V2", die.V2, out),
    ]
    (out / "AIM_RUN_2_report.json").write_text(
        json.dumps([{k: v for k, v in r.items() if k != "labels"} for r in reports], indent=1),
        encoding="utf8",
    )
    for r in reports:
        print(r["name"], r["placed_per_family"], "slots", r["slots_per_side"], r["check"])
    return reports


if __name__ == "__main__":
    main()
