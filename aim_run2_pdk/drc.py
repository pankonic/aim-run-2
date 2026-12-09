"""Run the foundry's KLayout DRC deck (.lydrc) headless on a GDS and read back the marker counts.

No deck text or rule value lives here. The wrapper only (a) sets the input layout, (b) redirects the report file and
(c) emulates the DRC-DSL preprocessor line `# %include <file>` that KLayout's GUI performs. The deck files are read from the
local PDK folder and are never modified. Results are an initial check only: the foundry runs its own golden deck.
"""

import re
import subprocess
import tempfile
from pathlib import Path

import klayout.db as kdb
from klayout import rdb

DECK_TIMEOUT = 3600  # seconds: the deck of a full die takes several minutes

WRAPPER = r"""
source($input)
$rep_file = $report
def report(desc, *rest)
  super(desc, $rep_file)
end
require 'rexml/document'
lydrc = $deck
doc = REXML::Document.new(File.read(lydrc))
text = doc.root.elements['text'].text
text = text.gsub(/^#\s*%include\s+(\S+)\s*$/) { File.read(File.join(File.dirname(lydrc), $1)) }
instance_eval(text, lydrc)
"""

DECK_RELATIVE = "AIM_ThickSiN_PDK_Klayout/AIM_ThickSiN_PDK_Klayout/drc/DRC_AIM_ThickSiN_PIC.lydrc"
FRAME_RELATIVE = "AIM_ThickSiN_PDK_Klayout/AIM_ThickSiN_PDK_Klayout/pymacros/AIM_SiN_chipframe/gds/frame_50mm2.gds"


def deck_path(pdk_root: str | Path) -> Path:
    p = Path(pdk_root) / DECK_RELATIVE
    if not p.is_file():
        raise FileNotFoundError("DRC entry deck not found under the PDK root")
    return p


def run_deck(
    gds: str | Path, report: str | Path, pdk_root: str | Path, klayout_exe: str | Path
) -> dict[str, int]:
    """Run the deck on `gds`; return {rule category: marker count} for categories with markers (absolute paths are used)."""
    gds, report = Path(gds).resolve(), Path(report).resolve()
    report.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory() as td:
        script = Path(td) / "run_deck.drc"
        script.write_text(WRAPPER, encoding="utf-8")
        r = subprocess.run(
            [
                str(klayout_exe), "-b", "-r", str(script),
                "-rd", f"input={gds}", "-rd", f"report={report}", "-rd", f"deck={deck_path(pdk_root)}",
            ],
            capture_output=True, text=True, timeout=DECK_TIMEOUT, check=False,
        )  # fmt: skip
    if r.returncode != 0 or not report.is_file():
        raise RuntimeError(f"DRC run failed (exit {r.returncode}): {r.stderr[-400:]}")
    strip_local_paths(report, deck_path(pdk_root).name)
    return read_markers(report)


GENERATOR = re.compile(r"<generator>.*?</generator>", re.DOTALL)


def strip_local_paths(report: str | Path, deck_name: str) -> None:
    """Replace the report's generator line (it holds the absolute path of a temporary script) with the deck file name."""
    p = Path(report)
    text = p.read_text(encoding="utf-8")
    new = GENERATOR.sub(f"<generator>drc: deck='{deck_name}'</generator>", text, count=1)
    p.write_text(new, encoding="utf-8", newline="")


def read_markers(report: str | Path) -> dict[str, int]:
    db = rdb.ReportDatabase("drc")
    db.load(str(report))
    return {c.name(): c.num_items() for c in db.each_category() if c.num_items()}


def category_count(report: str | Path) -> int:
    """Number of rule categories the deck created (a deck that created few or none did not run its rules)."""
    db = rdb.ReportDatabase("drc")
    db.load(str(report))
    return sum(1 for _ in db.each_category())


def place_with_frame(
    component_gds: str | Path, frame_gds: str | Path, out: str | Path, at: tuple[float, float]
) -> Path:
    """Write a GDS holding the foundry frame (read at run time, never stored) and the component placed at `at` (um)."""
    ly = kdb.Layout()
    ly.read(str(component_gds))
    comp = ly.top_cell()
    ly.read(str(frame_gds))
    frame = next(c for c in ly.top_cells() if c.cell_index() != comp.cell_index())
    top = ly.create_cell("TOP")
    top.insert(kdb.CellInstArray(frame.cell_index(), kdb.Trans()))
    top.insert(
        kdb.CellInstArray(comp.cell_index(), kdb.Trans(int(at[0] / ly.dbu), int(at[1] / ly.dbu)))
    )
    options = kdb.SaveLayoutOptions()
    options.gds2_max_vertex_count = 4000  # keeps every record below the signed 16-bit length
    ly.write(str(out), options)
    return Path(out)


# Value-free, local, supplemental. Kept as text (and written to a temporary file) because tracked *.drc files are not allowed here.
SUPPLEMENTAL_CURVES = r"""
# SUPPLEMENTAL, LOCAL: not a foundry check and not a substitute for the foundry deck.
# Reports edges longer than a limit that are not within one degree of axis-parallel or 45 degrees, on the given layers
# (curved outlines). On a grid, near-axis and near-45 edges of long run are grid effects, so they are left out.
# Inputs arrive with -rd: input (GDS), report (output .lyrdb), limit (micrometres), layers ("layer/datatype,layer/datatype").
source($input)
report("supplemental curve edge check (local, informational)", $report)
limit = $limit.to_f.um
$layers.split(",").each do |ld|
  layer, datatype = ld.split("/").map(&:to_i)
  edges = input(layer, datatype).edges
  long_edges = edges.with_length(limit * 1.001, nil)
  curved = long_edges
  [-90, -45, 0, 45, 90, 135, 180].each { |a| curved = curved.without_angle((a - 1).degree, (a + 1).degree) }
  curved.output("curve_edge_#{layer}_#{datatype}", "edge longer than the limit on a curve")
end
"""


def curve_edge_metric(
    gds: str | Path,
    report: str | Path,
    layers: list[tuple[int, int]],
    limit_um: float,
    klayout_exe: str | Path,
) -> dict[str, float]:
    """Run the supplemental curve-edge deck (local and informational, not a foundry check) and return its metric.

    Returns {"count": number of edges longer than the limit, "max_um": the longest}. The limit arrives at run time (it comes
    from the local constraints); nothing about it is stored in the deck.
    """
    gds, report = Path(gds).resolve(), Path(report).resolve()
    report.unlink(missing_ok=True)
    spec = ",".join(f"{a}/{b}" for a, b in layers)
    with tempfile.TemporaryDirectory() as td:
        script = Path(td) / "supplemental_curves.drc"
        script.write_text(SUPPLEMENTAL_CURVES, encoding="utf-8")
        r = subprocess.run(
            [
                str(klayout_exe), "-b", "-r", str(script),
                "-rd", f"input={gds}", "-rd", f"report={report}", "-rd", f"limit={limit_um}", "-rd", f"layers={spec}",
            ],
            capture_output=True, text=True, timeout=DECK_TIMEOUT, check=False,
        )  # fmt: skip
    if r.returncode != 0 or not report.is_file():
        raise RuntimeError(f"curve deck failed (exit {r.returncode}): {r.stderr[-400:]}")
    db = rdb.ReportDatabase("curves")
    db.load(str(report))
    count, longest = 0, 0.0
    for item in db.each_item():
        count += 1
        for v in item.each_value():
            if v.is_edge():
                longest = max(longest, v.edge().length())  # report geometry is in micrometres
    return {"count": count, "max_um": longest}
