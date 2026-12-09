"""Summary deck of the submission die AIM_RUN_2 (PowerPoint), generated from the manifest, the verification record, the analysis results and the GDS file.

Output goes to out/report (ignored by git). The deck holds layout images and run-time values: it is never committed or uploaded.
Run `uv run python -m analysis.run` and the die scripts first; then `uv run python designs/slides.py`.
Every number in the deck carries a label (published / simulated / predicted / assumed / design).
"""

import csv
import io
import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

from aim_run2_pdk import activate_pdk
from aim_run2_pdk.config import load_config
from aim_run2_pdk.layer_map import find_lyp
from analysis import inputs
from designs import test_band, victor_torres, zhu
from designs.common import split
from designs.rows import DIE_HEIGHT, SLOT_PITCH

ROOT = Path(__file__).resolve().parents[1]
DESIGNS = ROOT / "out" / "designs"
ANALYSIS = ROOT / "out" / "analysis"
REPORT = ROOT / "out" / "report"
DECK = REPORT / "AIM_RUN_2_summary.pptx"
DIE = "AIM_RUN_2"

SLIDE_W, SLIDE_H = 13.333, 7.5  # inches (16:9)
MARGIN = 0.35
MAX_BLANK = (
    0.995  # an image whose pixels are almost all background is treated as an empty rendering
)
BODY_PT = 9  # assumed value: slide text size (points)
TEXT_PT = 10  # assumed value
SMALL_PT = 8  # assumed value
MIN_PER_LINE = 1  # assumed value: fewest characters counted per text line
MIN_CELL_WIDTH = 0.25  # assumed value: narrowest usable cell (inches)
COLUMN_GAP = 0.1  # assumed value: gap between text columns (inches)
SUMMARY_TOP = 0.5  # assumed value (inches)
SUMMARY_BOX = 1.5  # assumed value: height of the summary text (inches)
ROWS_TABLE_TOP = 2.1  # assumed value (inches)
ROW_COLUMNS = (1.1, 1.5, 0.8, 0.9)  # assumed value: widths of the row table columns (inches)
PARAM_TOP = 0.8  # assumed value: top of the parameter text columns (inches)
PARAM_HEIGHT = 2.6  # assumed value (inches)
COMPLIANCE_TOP = 3.9  # assumed value (inches)
COMPLIANCE_COLUMNS = (4.2, 8.4)  # assumed value (inches)
QE_COLUMNS = (0.8, 1.0, 1.8)  # assumed value (inches)
CHAR_EM = 0.55  # average character width as a fraction of the font size (conservative estimate)
LINE_EM = 1.25  # line height as a fraction of the font size
CELL_MARGIN = 0.1  # assumed value: left plus right margin of a table cell (inches)
CELL_MARGIN_V = 0.07  # inches, top plus bottom padding of a table cell
LABEL_WORDS = ("published", "simulated", "predicted", "assumed", "owner", "design")
Q0_STYLES = {1e6: ":", 3e6: "--", 10e6: "-"}
DEVICE_COLORS = {"dev2": "#1f6f8b", "dev3": "#c4571a"}


# ----- labels -----------------------------------------------------------------------------------------------------


def tag(label: str) -> str:
    """The label word of a provenance string: its leading word (before the first colon or space); otherwise the word that appears earliest.
    'design' when none is named. A word later in the text (for example 'published Qe' inside a simulated value) never decides."""
    low = label.lower().strip()
    lead = low.split(":")[0].split(" ")[0] if low else ""
    if lead in LABEL_WORDS:
        return lead
    found = [(low.find(word), word) for word in LABEL_WORDS if word in low]
    return min(found)[1] if found else "design"


def entry(table: dict, key: str) -> tuple:
    """(value, label word) of a device table entry."""
    value, label = split(table[key])
    return value, tag(label)


def tagged(table: dict, key: str, fmt: str = "{:g}") -> str:
    if key not in table:
        return "-"
    value, word = entry(table, key)
    return "-" if value is None else f"{fmt.format(value)} ({word})"


# ----- manifest tables --------------------------------------------------------------------------------------------


def load_manifest(die: str) -> dict:
    return json.loads((DESIGNS / f"{die}.manifest.json").read_text(encoding="utf8"))


def device_table(family: str) -> dict:
    module, key = (
        (zhu, family.removeprefix("zhu_"))
        if family.startswith("zhu_")
        else (victor_torres, family.removeprefix("torres_"))
    )
    return module.DEVICES[key]


def family_parameters(family: str) -> list[str]:
    t = device_table(family)
    if family.startswith("zhu_"):
        return [
            f"NR ring radius / width: {tagged(t, 'nr_radius')} um / {tagged(t, 'nr_width')} um",
            f"RC ring radius / width: {tagged(t, 'rc_radius')} um / {tagged(t, 'rc_width')} um",
            f"RC bus gap / width / wrap: {tagged(t, 'rc_bus_gap')} / {tagged(t, 'rc_bus_width')} / {tagged(t, 'rc_wrap_angle')} deg",
            f"NR bus gap / width / wrap: {tagged(t, 'nr_bus_gap')} / {tagged(t, 'nr_bus_width')} / {tagged(t, 'nr_wrap_angle')} deg",
        ]
    lines = [
        f"main ring radius / width: {tagged(t, 'main_radius')} um / {tagged(t, 'main_width')} um",
        f"aux ring radius / width: {tagged(t, 'aux_radius')} um / {tagged(t, 'aux_width')} um",
        f"bus gaps main / aux: {tagged(t, 'gap_main_bus')} / {tagged(t, 'gap_aux_bus')} um",
        f"bus width: {tagged(t, 'bus_width')} um",
    ]
    if "gap_second_bus" in t:
        lines.append(f"second bus gap: {tagged(t, 'gap_second_bus')} um")
    return lines


def row_gaps(manifest: dict, row: str) -> list[float]:
    """Distinct ring-ring gaps of the devices of one row, sorted (design values)."""
    return sorted(
        {
            c["ring_ring_um"]
            for c in manifest["couplers"]
            if c["row"] == row and "ring_ring_um" in c and c["family"] != "test_rings"
        }
    )


def die_rows(die: str) -> list[list[str]]:
    manifest = load_manifest(die)
    rows = [["Row", "Family", "Devices", "Ring-ring gaps (um, design)", "Couplers"]]
    for r in manifest["report"]["rows"]:
        gaps = row_gaps(manifest, r["row"])
        shown = ", ".join(f"{g:g}" for g in gaps) if gaps else "-"
        rows.append([r["row"], r["family"], str(r["n"]), shown, str(r["slots_per_side"] * 2)])
    for t in manifest["report"]["test_rows"]:
        rows.append(
            [f"{t['kind']} (test)", "test band", str(t["count"]), "-", str(t["slots_per_side"] * 2)]
        )
    return rows


def die_summary(die: str) -> list[str]:
    rep = load_manifest(die)["report"]
    box = rep["check"]["bbox_um"]
    bends = rep["bends"]
    skipped = rep["skipped_slots"]
    return [
        f"{sum(rep['placed_per_family'].values())} devices in {len(rep['rows'])} rows plus a test band of {sum(t['count'] for t in rep['test_rows'])} structures",
        f"{rep['slots_per_side']} facet slots per side on the {rep.get('pitch_um', SLOT_PITCH):g} um grid (owner value); {rep['slots_per_side'] * 2} couplers; unused grid positions: left {skipped['left']}, right {skipped['right']}",
        f"content height {box[3] - box[1]:.0f} um of the {DIE_HEIGHT:g} um die height (owner value); the waveguide tips reach into the frame as the guide requires",
        f"bends per routed bus: maximum {bends['max']}, mean {bends['mean']}; {bends['two_or_fewer']} of {bends['routes']} routes have two bends or fewer",
    ]


# ----- layout image -----------------------------------------------------------------------------------------------


def render_layout(die: str, out: Path, width: int = 1500) -> Path:
    """Render the die with the official layer properties (local KLayout, nothing is sent anywhere)."""
    from klayout import lay

    lyp = find_lyp(load_config()["AIM_PDK_ROOT"])
    view = lay.LayoutView()
    view.load_layout(str(DESIGNS / f"{die}.gds"), True)
    view.load_layer_props(str(lyp))
    view.max_hier()
    view.zoom_fit()
    out.parent.mkdir(parents=True, exist_ok=True)
    view.save_image(str(out), width, int(width * 1.38))
    return out


# ----- plots from the analysis results ----------------------------------------------------------------------------


def read_rows() -> list[dict]:
    """Analysis summary rows of all dies, one per (family, gap, Q0); numbers parsed."""
    seen: dict[tuple, dict] = {}
    for path in sorted(ANALYSIS.glob("*_summary.csv")):
        for r in csv.DictReader(path.open(encoding="utf8")):
            row = {
                k: (float(v) if v not in ("", None) and k not in ("family",) else v)
                for k, v in r.items()
            }
            seen[(row["family"], round(row["ring_ring_um"], 4), row["q0"])] = row
    return list(seen.values())


def read_paths(dies=(DIE,)) -> list[float]:
    totals = []
    for die in dies:
        path = ANALYSIS / f"{die}_paths.csv"
        if path.exists():
            totals += [float(r["total_db"]) for r in csv.DictReader(path.open(encoding="utf8"))]
    return totals


def series(rows: list[dict], family: str, q0: float, field: str) -> tuple[list[float], list[float]]:
    pts = sorted(
        (r["ring_ring_um"], r[field]) for r in rows if r["family"] == family and r["q0"] == q0
    )
    return [p[0] for p in pts], [p[1] for p in pts]


def simulation_figure(out: Path) -> Path:
    rows = read_rows()
    fig, ax = plt.subplots(1, 3, figsize=(10.2, 3.1))
    for dev, color in DEVICE_COLORS.items():
        x, y = series(rows, f"zhu_{dev}", inputs.Q0_SWEEP[1], "splitting_ghz")
        ax[0].plot(x, y, "o-", color=color, label=f"Zhu {dev}")
        for q0, style in Q0_STYLES.items():
            x, y = series(rows, f"zhu_{dev}", q0, "gamma")
            ax[1].plot(x, y, style, marker="o", ms=3, color=color, label=f"{dev} Q0 {q0 / 1e6:g} M")
    ax[0].set(
        title="Zhu splitting (predicted, Q0 3 M)",
        xlabel="ring-ring gap (um)",
        ylabel="splitting (GHz)",
    )
    ax[1].set(
        title="Zhu Gamma (predicted)", xlabel="ring-ring gap (um)", ylabel="Gamma", yscale="log"
    )
    for dev, color in (("dev1", "#1f6f8b"), ("dev2", "#c4571a")):
        x, y = series(rows, f"torres_{dev}", inputs.Q0_SWEEP[1], "shift_ghz")
        ax[2].plot(x, y, "o-", color=color, label=f"Torres {dev} (predicted)")
        ax[2].axhline(
            inputs.TORRES[dev]["published_shift_ghz"],
            color=color,
            ls="--",
            lw=1,
            label=f"{dev} published {inputs.TORRES[dev]['published_shift_ghz'] * 1000:g} MHz",
        )
    ax[2].set(title="Torres pump-mode shift", xlabel="ring-ring gap (um)", ylabel="shift (GHz)")
    for a in ax:
        a.grid(alpha=0.3)
        a.legend(fontsize=6)
    fig.tight_layout()
    fig.savefig(out, dpi=170)
    plt.close(fig)
    return out


def loss_figure(out: Path) -> Path:
    totals = read_paths()
    fig, a = plt.subplots(figsize=(3.4, 2.4))
    a.hist(totals, bins=20, color="#1f6f8b")
    a.set(title="Loss per facet path (assumed items)", xlabel="total (dB)", ylabel="paths")
    fig.tight_layout()
    fig.savefig(out, dpi=170)
    plt.close(fig)
    return out


# ----- table text fit (font-metric estimate) -----------------------------------------------------------------------


def cell_lines(text: str, width_in: float, pt: float = BODY_PT) -> int:
    usable = max(width_in - CELL_MARGIN, MIN_CELL_WIDTH)
    per_line = max(int(usable / (CHAR_EM * pt / 72)), 1)
    return sum(max(math.ceil(len(part) / per_line), 1) for part in text.split("\n"))


def row_height(cells: list[str], widths: list[float], pt: float = BODY_PT) -> float:
    lines = max(cell_lines(c, w, pt) for c, w in zip(cells, widths, strict=True))
    return lines * LINE_EM * pt / 72 + CELL_MARGIN_V


# ----- slide building -----------------------------------------------------------------------------------------------


def add_text(slide, left, top, width, height, lines, pt=TEXT_PT, bold_first=False):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    frame = box.text_frame
    frame.word_wrap = True
    for i, line in enumerate(lines):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        p.text = line
        p.font.size = Pt(pt + (4 if bold_first and i == 0 else 0))
        p.font.bold = bool(bold_first and i == 0)
    return box


def add_table(slide, left, top, widths, rows, pt=BODY_PT):
    """Table with rows sized from the text-fit estimate; returns (shape, bottom in inches)."""
    heights = [row_height(r, widths, pt) for r in rows]
    shape = slide.shapes.add_table(
        len(rows), len(widths), Inches(left), Inches(top), Inches(sum(widths)), Inches(sum(heights))
    )
    table = shape.table
    for j, w in enumerate(widths):
        table.columns[j].width = Inches(w)
    for i, row in enumerate(rows):
        table.rows[i].height = Inches(heights[i])
        for j, text in enumerate(row):
            cell = table.cell(i, j)
            cell.text = text
            for p in cell.text_frame.paragraphs:
                p.font.size = Pt(pt)
                p.font.bold = i == 0
                if i == 0:
                    p.font.color.rgb = RGBColor(255, 255, 255)
    return shape, top + sum(heights)


def die_slide(prs, die: str, image: Path):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    height = SLIDE_H - 2 * MARGIN
    slide.shapes.add_picture(str(image), Inches(MARGIN), Inches(MARGIN), height=Inches(height))
    left = MARGIN + height / 1.38 + 0.3
    width = SLIDE_W - left - MARGIN
    add_text(
        slide, left, MARGIN, width, 0.5, [f"{die}: layout (submission die)"], pt=14, bold_first=True
    )
    add_text(slide, left, MARGIN + SUMMARY_TOP, width, SUMMARY_BOX, die_summary(die))
    first, second, third, last = ROW_COLUMNS
    widths = [first, second, third, width - sum(ROW_COLUMNS), last]
    add_table(slide, left, MARGIN + ROWS_TABLE_TOP, widths, die_rows(die))
    return slide


def compliance_rows(die: str) -> list[list[str]]:
    """Frame, label and deck results of the die from its verification record (checked results, not claims)."""
    rec = json.loads((DESIGNS / f"{die}.verification.json").read_text(encoding="utf8"))
    frame, printed = rec["frame_check"], rec["printed_labels"]
    markers = sum(rec["deck_markers"].values())
    return [
        ["Check", "Result"],
        [
            "Chip frame in the die (foundry file, read at run time)",
            "present and equal to the foundry frame"
            if frame["frame_present"] and frame["frame_matches_foundry_file"]
            else "FAILED",
        ],
        [
            "Waveguide tips reaching into the frame",
            f"{frame['tips_in_frame']} tips, depth {frame['tip_depth_um'][0]:g} to {frame['tip_depth_um'][1]:g} um (within the range the guide allows)",
        ],
        [
            "Content inside the usable area (plus the tip reach)",
            "yes" if not frame["violations"] else "; ".join(frame["violations"]),
        ],
        [
            "Printed polygon labels beside every coupler",
            f"{printed['couplers'] - len(printed['without_printed_text'])} of {printed['couplers']} couplers",
        ],
        [
            "Label texts unique per facet; GDS labels agree with the manifest",
            f"{'yes' if printed['unique_per_facet'] else 'NO'}; {'yes' if rec['labels_agree'] else 'NO'}",
        ],
        [
            "Official deck, as run locally (initial check, not the foundry's)",
            f"{rec['deck_categories']} categories created, {markers} markers",
        ],
        ["Foundry export macro", "not run"],
    ]


def rows_slide(prs, die: str):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_text(
        slide,
        MARGIN,
        0.2,
        12,
        0.4,
        ["Device rows, their parameters, and frame / label / deck compliance"],
        pt=14,
        bold_first=True,
    )
    families = list(dict.fromkeys(r["family"] for r in load_manifest(die)["report"]["rows"]))
    column_width = 3.15
    for k, family in enumerate(families):
        lines = [family] + ["   " + p for p in family_parameters(family)]
        add_text(
            slide,
            MARGIN + k * (column_width + COLUMN_GAP),
            PARAM_TOP,
            column_width,
            PARAM_HEIGHT,
            lines,
            pt=SMALL_PT,
        )
    add_table(
        slide, MARGIN, COMPLIANCE_TOP, list(COMPLIANCE_COLUMNS), compliance_rows(die), pt=SMALL_PT
    )
    add_text(
        slide,
        MARGIN,
        3.55,
        12.5,
        0.3,
        [
            "Parameter labels in brackets; gaps and radii in um. Compliance rows are results of the local checks."
        ],
        pt=SMALL_PT,
    )
    return slide


def qe_rows() -> list[list[str]]:
    rows = [["Gap (um)", "Qe (million)", "label"]]
    rows += [[f"{g:g}", f"{q:g}", "simulated (FEM, 750 nm)"] for g, q in inputs.POINT_QE_TABLE]
    return rows


def simulation_slide(prs, tmp: Path):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_text(
        slide,
        MARGIN,
        0.2,
        12,
        0.4,
        ["SAX circuit simulations: every result is PREDICTED, nothing is measured"],
        pt=14,
        bold_first=True,
    )
    slide.shapes.add_picture(
        str(simulation_figure(tmp / "sweeps.png")), Inches(MARGIN), Inches(0.75), width=Inches(9.0)
    )
    qe_widths = list(QE_COLUMNS)
    _shape, bottom = add_table(slide, 9.55, 0.8, qe_widths, qe_rows())
    add_text(
        slide,
        9.55,
        bottom + 0.05,
        3.5,
        0.9,
        ["Point-coupler Qe against gap, Torres main ring (MATLAB FEM, simulated)."],
        pt=SMALL_PT,
    )
    for k, name in enumerate(("zhu_spectra.png", "torres_spectra.png")):
        slide.shapes.add_picture(
            str(ANALYSIS / name), Inches(MARGIN + k * 4.65), Inches(3.55), width=Inches(4.55)
        )
    slide.shapes.add_picture(
        str(loss_figure(tmp / "loss.png")), Inches(9.55), Inches(3.55), width=Inches(3.4)
    )
    notes = [
        "Inputs: ring radii and ng simulated (750 nm); Qe targets published (Z p8, H p9); intrinsic Q 1/3/10 M assumed; losses assumed (0.5 dB/cm, 3 dB per facet, 0.005 dB per bend, 0.01 dB per crossing).",
        "Torres shift is about 2.5 times the published measured shift (model overestimates; open item). Spectra: Q0 3 M, first-pass sweep point.",
    ]
    add_text(slide, MARGIN, 6.35, 12.5, 0.9, notes, pt=SMALL_PT)
    return slide


TEST_NOTES = {
    "intrinsic": "intrinsic Q from the linewidth of a weakly coupled ring",
    "point": "coupling against gap (Qe) of a point coupler",
    "pulley": "pulley coupling against wrap angle",
    "heater": "heater efficiency (tuning against power)",
    "straight": "straight-through reference (facet-to-facet loss; propagation loss comes from the intrinsic-Q rings)",
    "crossings": "loss of metal crossings over a bus",
}


def test_note(name: str) -> str:
    return next(v for k, v in TEST_NOTES.items() if name.startswith(k))


def test_rows() -> list[list[str]]:
    activate_pdk()  # the test-band tables read the active PDK
    rows = [["Structure", "Measures"]]
    names = [n for n, _ in test_band.calibration_set()] + [
        s["name"] for s in test_band.line_blocks_spec()
    ]
    rows += [[n, test_note(n)] for n in names]
    return rows


intrinsic_q = " / ".join(f"{q / 1e6:g}" for q in inputs.Q0_SWEEP) + " M"
ASSUMPTIONS = [
    f"Assumed values (not measured): facet loss {inputs.FACET_DB:g} dB, propagation {inputs.PROPAGATION_DB_PER_CM:g} dB/cm, bend and crossing losses, probe keep-out, snapping margin, end margins, bend radius, intrinsic Q {intrinsic_q}, test-structure spacings, first-pass sweep steps.",
    "Open: pulley wrap values assume a circular model (Euler transitions not modelled); Zhu Dev 3 mode picked by highest effective index only; Torres shift model is about 2.5 times the published shift.",
    "Not done: no fabrication export, no measured data; the official deck result is zero markers on the generated dies (checked), which is not a release.",
    f"Owner values: 1550 nm pump, {SLOT_PITCH:g} um facet pitch, 6000 x 8500 um die, 750 nm SiN, two buses per device, a heater above each ring.",
]


def test_slide(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_text(
        slide,
        MARGIN,
        0.2,
        12,
        0.4,
        ["Test band (structures listed below) and key assumptions"],
        pt=14,
        bold_first=True,
    )
    widths = [2.2, 4.4]
    rows = test_rows()
    _, _bottom = add_table(slide, MARGIN, 0.8, widths, rows, pt=SMALL_PT)
    add_text(slide, 7.3, 0.8, SLIDE_W - 7.3 - MARGIN, 5.5, ASSUMPTIONS, pt=TEXT_PT)
    return slide


# ----- build and checks ---------------------------------------------------------------------------------------------


def build(out: Path = DECK) -> Path:
    activate_pdk()
    REPORT.mkdir(parents=True, exist_ok=True)
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(SLIDE_W), Inches(SLIDE_H)
    die_slide(prs, DIE, render_layout(DIE, REPORT / f"{DIE}.png"))
    rows_slide(prs, DIE)
    simulation_slide(prs, REPORT)
    test_slide(prs)
    prs.save(str(out))
    return out


def text_height(shape) -> float:
    """Estimated height in inches of the text of a text box (font-metric estimate)."""
    width = shape.width / 914400
    total = 0.0
    for p in shape.text_frame.paragraphs:
        pt = p.font.size.pt if p.font.size else BODY_PT
        per_line = max(int(width / (CHAR_EM * pt / 72)), MIN_PER_LINE)
        total += max(math.ceil(len(p.text) / per_line), 1) * LINE_EM * pt / 72
    return total


def blank_fraction(blob: bytes) -> float:
    """Share of pixels equal to the background (the corner pixel); a rendering without content is near 1."""
    img = np.asarray(Image.open(io.BytesIO(blob)).convert("RGB"))
    return float((img == img[0, 0]).all(axis=2).mean())


def check(path: Path = DECK) -> dict:
    """Programmatic checks: slide count, shapes inside the slide, pictures present, table rows fit the slide."""
    prs = Presentation(str(path))
    problems, pictures = [], 0
    for n, slide in enumerate(prs.slides, 1):
        for shape in slide.shapes:
            if (
                shape.left < 0
                or shape.top < 0
                or shape.left + shape.width > prs.slide_width
                or shape.top + shape.height > prs.slide_height
            ):
                problems.append(f"slide {n}: {shape.shape_type} outside the slide")
            if (
                shape.has_text_frame
                and shape.shape_type == 17
                and text_height(shape) > shape.height / 914400 + 0.05
            ):
                problems.append(
                    f"slide {n}: text box overflows ({text_height(shape):.2f} in needed)"
                )
            if shape.shape_type == 13:
                pictures += 1
                if not shape.image.blob:
                    problems.append(f"slide {n}: empty image")
                elif blank_fraction(shape.image.blob) > MAX_BLANK:
                    problems.append(f"slide {n}: image is almost blank")
    return {"slides": len(prs.slides), "pictures": pictures, "problems": problems}


if __name__ == "__main__":
    deck = build()
    print(deck, check(deck))
