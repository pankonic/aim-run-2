"""Run the foundry's KLayout DRC deck (.lydrc) headless on a GDS and read back the marker counts.

No deck text or rule value lives here. The wrapper only (a) sets the input layout, (b) redirects the report file and
(c) emulates the DRC-DSL preprocessor line `# %include <file>` that KLayout's GUI performs. The deck files are read from the
local PDK folder and are never modified. Results are an initial check only: the foundry runs its own golden deck.
"""

import subprocess
import tempfile
from pathlib import Path

import klayout.db as kdb
from klayout import rdb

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
            capture_output=True, text=True, timeout=600, check=False,
        )  # fmt: skip
    if r.returncode != 0 or not report.is_file():
        raise RuntimeError(f"DRC run failed (exit {r.returncode}): {r.stderr[-400:]}")
    return read_markers(report)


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
    ly.write(str(out))
    return Path(out)
