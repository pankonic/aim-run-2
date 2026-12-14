"""Build the parameters PDF: `uv run python docs/parameters/build.py [--tests "523 passed"]`.

Reads configs/*.toml, out/gds/*.manifest.json and out/gds/verification.json, fills {{GENERATED}}, {{COMMIT}} and {{DATE}} of
narrative.html and prints it to AIM_Run2_parameters.pdf with a local headless Chromium-based browser (the path comes from the local
configuration key PDF_BROWSER_EXE or the environment variable of that name). Values the configs mark as read from the PDK print as
"from the PDK (not printed)"; no rule value and no local file content is read or printed.
"""

import argparse
import datetime
import html
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from aim_run2_pdk.config import load_config
from configs import load

HERE = Path(__file__).resolve().parent
GDS = ROOT / "out" / "gds"
PDK_TEXT = "from the PDK (not printed)"
DIES = {"ZHU": "zhu", "VICTOR_TORRES": "victor_torres"}
STYLE = """
@page { size: A4; margin: 40pt 34pt; }
body { font-family: Segoe UI, Arial, sans-serif; font-size: 9.5pt; color: #111; }
h1 { font-size: 18pt; } h2 { font-size: 13pt; margin-top: 18pt; border-bottom: 1px solid #888; page-break-after: avoid; }
h3 { font-size: 10.5pt; margin-bottom: 3pt; page-break-after: avoid; }
table { border-collapse: collapse; inline-size: 100%; margin: 4pt 0 8pt 0; }
th, td { border: 1px solid #aaa; padding: 2pt 4pt; text-align: left; vertical-align: top; }
th { background: #eee; } .small { font-size: 8.5pt; color: #333; } code { font-size: 8.5pt; }
"""


def esc(v) -> str:
    return html.escape(str(v))


def fmt(v, source: str = "") -> str:
    if (
        v is None
    ):  # a config value "pdk": read from the PDK, or set when the die is built (the source says which)
        return PDK_TEXT if re.search(r"PDK|minimum", source) else "set at build time (see source)"
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, (list, tuple)):
        if any(isinstance(x, (list, tuple)) for x in v):
            return "; ".join("(" + fmt(x) + ")" for x in v)
        return ", ".join(fmt(x) for x in v)
    if isinstance(v, float):
        return f"{v:.6g}"
    return str(v)


def table(header, rows) -> str:
    head = "".join(f"<th>{esc(h)}</th>" for h in header)
    body = "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in r) + "</tr>" for r in rows)
    return f"<table><tr>{head}</tr>{body}</table>"


def sources(name: str) -> dict[tuple[str, str], str]:
    """(section, key) -> the source comment of a config value line."""
    out, section = {}, ""
    for line in (ROOT / "configs" / f"{name}.toml").read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\[([^\]]+)\]", line)
        if m:
            section = m.group(1)
            continue
        m = re.match(r"^([A-Za-z_0-9]+)\s*=\s*(.*?)\s*#\s*(.+)$", line)
        if m:
            out[(section, m.group(1))] = m.group(3).strip()
    return out


def manifest(name: str) -> dict:
    return json.loads((GDS / f"{name}.manifest.json").read_text(encoding="utf-8"))


def die_summary() -> str:
    verification = {
        d["die"]: d
        for d in json.loads((GDS / "verification.json").read_text(encoding="utf-8"))["dies"]
    }
    rows = []
    for die in DIES:
        report = manifest(die)["report"]
        check = report["check"]
        box = check["bbox_um"]
        ver = verification[die]
        counts = [r["n"] for r in report["rows"]]
        rows.append(
            [
                die,
                f"6000 x 8500 (frame present: {fmt(ver['frame_check']['frame_present'])})",
                f"{len(counts)} rows x {max(counts)} columns",
                sum(counts),
                f"{report['slots_per_side']} per side",
                f"{report['pitch_um']:g}",
                "; ".join(
                    f"{r['row']}: {r['y_range_um'][0]:g}-{r['y_range_um'][1]:g}"
                    for r in report["rows"]
                ),
                f"x {box[0]:g} to {box[2]:g}, y {box[1]:g} to {box[3]:g}",
            ]
        )
    header = [
        "Die",
        "Chip (um), frame",
        "Grid",
        "Devices",
        "Facet couplers",
        "Pitch (um)",
        "Row heights, y range (um)",
        "Content bounding box (um)",
    ]
    return "<h2>Generated: the dies</h2>" + table(header, rows)


def design_tables() -> str:
    out = [
        "<h2>Generated: parameters per design</h2><p class='small'>Every value of the configuration, with its source label. Values read from the PDK are not printed.</p>"
    ]
    for die, cfg_name in DIES.items():
        cfg = load(cfg_name)
        src = sources(cfg_name)
        designs = [k for k in ("design1", "design2") if k in cfg]
        for design in designs:
            rows = []
            for key, value in cfg[design].items():
                label = src.get((design, key)) or src.get(("design1", key), "")
                rows.append([key, fmt(value, label), label])
            out.append(f"<h3>{esc(die)}, {esc(design)}: {esc(cfg[design]['name'])}</h3>")
            out.append(table(["Parameter", "Value", "Source"], rows))
        for section in ("bus", "sweep", "die"):
            rows = [
                [k, fmt(v, src.get((section, k), "")), src.get((section, k), "")]
                for k, v in cfg[section].items()
            ]
            out.append(
                f"<h3>{esc(die)}, [{section}]</h3>" + table(["Parameter", "Value", "Source"], rows)
            )
    shared = load("defaults")
    dsrc = sources("defaults")
    for section in ("coupler", "edge_coupler", "heater", "crossing", "pulley_coupler", "die"):
        rows = [
            [k, fmt(v, dsrc.get((section, k), "")), dsrc.get((section, k), "")]
            for k, v in shared[section].items()
        ]
        out.append(f"<h3>Shared, [{section}]</h3>" + table(["Parameter", "Value", "Source"], rows))
    return "".join(out)


def grid_tables() -> str:
    out = ["<h2>Generated: sweep grid and coupler labels</h2>"]
    for die in DIES:
        couplers = manifest(die)["couplers"]
        devices = {}
        for c in couplers:
            devices.setdefault((c["row"], c["device_index"]), c)
        rows = []
        for (row, idx), c in sorted(devices.items(), key=lambda kv: (int(kv[0][0]), kv[0][1])):
            col = chr(ord("A") + idx)
            rows.append(
                [
                    f"{row}{col}",
                    c["family"],
                    f"{c['ring_ring_um']:g}",
                    f"{c['row_gap_um']:g}",
                    f"{c.get('predicted_j_over_2pi_ghz', 0):.3f}",
                ]
            )
        out.append(f"<h3>{esc(die)}: sweep grid (device label = row + column letter)</h3>")
        out.append(
            table(
                [
                    "Device",
                    "Design",
                    "Ring-ring gap (um)",
                    "Row bus gap (um)",
                    "Predicted J/2pi (GHz, simulated)",
                ],
                rows,
            )
        )
        rows = [
            [
                c["label"],
                c["side"],
                f"{c['x_um']:g}",
                f"{c['y_um']:g}",
                c["port"],
                c["row"],
                c["family"],
                f"{c['route_length_um']:g}",
                c["bends"],
            ]
            for c in sorted(couplers, key=lambda c: (c["side"], c["y_um"]))
        ]
        out.append(f"<h3>{esc(die)}: facet couplers</h3>")
        out.append(
            table(
                [
                    "Label",
                    "Facet",
                    "x (um)",
                    "y (um)",
                    "Port",
                    "Row",
                    "Design",
                    "Route length (um)",
                    "Bends",
                ],
                rows,
            )
        )
    return "".join(out)


def bus_roles() -> str:
    rows = []
    for device in ("zhu_design1", "victor_torres_design1"):
        seen = {}
        for p in manifest(device)["ports"]:
            seen.setdefault(p["bus"], (p["bus_role"], ", ".join(p["coupled_rings"])))
        rows += [[device, f"bus {bus}", role, rings] for bus, (role, rings) in sorted(seen.items())]
    return "<h2>Generated: bus mapping</h2>" + table(
        ["Device", "Bus", "Role", "Rings it couples"], rows
    )


def verification(tests: str) -> str:
    data = json.loads((GDS / "verification.json").read_text(encoding="utf-8"))
    rows = []
    for d in data["dies"]:
        report = manifest(d["die"])["report"]["check"]
        frame = d["frame_check"]
        rows.append(
            [
                d["die"],
                f"{d['deck_categories']} categories, {sum(d['deck_markers'].values())} markers",
                f"present {fmt(frame['frame_present'])}, equals foundry file {fmt(frame['frame_matches_foundry_file'])}, violations {len(frame['violations'])}",
                f"agree {fmt(d['labels_agree'])}, unique per side {fmt(d['labels_unique_per_side'])}",
                f"{report['parts']} / {report['parts_expected']}; text {report['text_parts']} / {report['text_parts_expected']}",
                f"{report['space_violations']} / {report['probe_keepout_violations']}",
                d["sha256"],
            ]
        )
    head = [
        "Die",
        "Official deck",
        "Frame check",
        "Labels",
        "Waveguide parts (found / expected)",
        "Spacing / keep-out violations",
        "GDS sha256",
    ]
    versions = data["versions"]
    text = f"<p>Tools: {esc(versions['klayout'])}; deck file {esc(versions['deck'])}. Test suite: {esc(tests)}. This is not a fabrication release.</p>"
    return "<h2>Generated: verification</h2>" + text + table(head, rows)


def commit() -> str:
    out = subprocess.run(
        ["git", "rev-parse", "--short", "HEAD"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    return out.stdout.strip() or "unknown"


def render(page: Path, pdf: Path, browser: str) -> None:
    subprocess.run(
        [
            browser,
            "--headless",
            "--disable-gpu",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf}",
            page.as_uri(),
        ],
        check=True,
        capture_output=True,
        timeout=180,
    )


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--tests",
        default="not recorded",
        help='test result text, for example "523 passed, 0 failed"',
    )
    args = ap.parse_args()
    generated = (
        die_summary() + bus_roles() + design_tables() + grid_tables() + verification(args.tests)
    )
    text = (HERE / "narrative.html").read_text(encoding="utf-8")
    text = (
        text.replace("{{GENERATED}}", generated)
        .replace("{{COMMIT}}", commit())
        .replace("{{DATE}}", datetime.date.today().isoformat())
    )
    page = f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>AIM Run 2 parameters</title><style>{STYLE}</style></head><body>{text}</body></html>"
    pdf = HERE / "AIM_Run2_parameters.pdf"
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "parameters.html"
        path.write_text(page, encoding="utf-8")
        browser = load_config().get("PDF_BROWSER_EXE")
        if not browser or not Path(browser).is_file():
            raise SystemExit(
                "error: set PDF_BROWSER_EXE (config.local.toml or environment) to a Chromium-based browser executable"
            )
        render(path, pdf, browser)
    print(pdf)


if __name__ == "__main__":
    main()
