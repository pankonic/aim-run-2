"""Open a GDS in the KLayout GUI with the foundry layer properties, full hierarchy and zoom to fit; optionally with DRC markers.

The window is started detached: the Python call returns at once. KLayout reloads a layout file that changed on disk (it asks
once, or reloads silently when configured so), so one window can follow repeated rebuilds of the same file.

KLayout options used (checked against `klayout -h` of the installed version):
  -l <lyp file>   layer properties        -m <database file>  load a report database into the previous layout view
  -rr <script>    run a script after the files are loaded and keep the application running
The layer properties file is read from the local PDK folder and never modified. The startup script is written to a temporary
file because tracked macro files are not allowed in this repository.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

from aim_run2_pdk.config import load_config
from aim_run2_pdk.drc import run_deck
from aim_run2_pdk.layer_map import find_lyp

# Ruby, run by KLayout after the layout is loaded: show all hierarchy levels and fit the view to the layout.
STARTUP_MACRO = """\
view = RBA::LayoutView.current
if view
  view.max_hier
  view.zoom_fit
end
"""


def klayout_executable(config: dict[str, str]) -> Path:
    exe = config.get("KLAYOUT_EXE")
    if not exe or not Path(exe).is_file():
        raise FileNotFoundError(
            "KLayout executable not found: set KLAYOUT_EXE (environment or config.local.toml)"
        )
    return Path(exe)


def build_command(
    klayout_exe: str | Path,
    gds: str | Path,
    lyp: str | Path,
    macro: str | Path,
    lyrdb: str | Path | None = None,
) -> list[str]:
    """Command line for the GUI. The report database goes after the layout so it loads into that layout's view."""
    cmd = [str(klayout_exe), "-l", str(lyp), str(Path(gds).resolve())]
    if lyrdb is not None:
        cmd += ["-m", str(Path(lyrdb).resolve())]
    return [*cmd, "-rr", str(macro)]


def drc_report_path(gds: str | Path) -> Path:
    gds = Path(gds)
    return gds.with_name(gds.stem + ".drc.lyrdb")


def view(
    gds: str | Path, drc: bool = False, config: dict[str, str] | None = None
) -> subprocess.Popen:
    """Open `gds` in KLayout; with `drc`, run the official deck first and open its report in the Marker Browser."""
    config = load_config() if config is None else config
    gds = Path(gds)
    if not gds.is_file():
        raise FileNotFoundError(f"GDS not found: {gds}")
    exe = klayout_executable(config)
    pdk = config.get("AIM_PDK_ROOT")
    if not pdk:
        raise FileNotFoundError("AIM_PDK_ROOT is not configured")
    lyp = find_lyp(pdk)
    lyrdb = None
    if drc:
        lyrdb = drc_report_path(gds)
        counts = run_deck(gds, lyrdb, pdk, exe)
        print(f"DRC markers: {sum(counts.values())} in {len(counts)} rule categories ({lyrdb})")
    with tempfile.NamedTemporaryFile("w", suffix=".rb", delete=False, encoding="utf-8") as f:
        f.write(STARTUP_MACRO)  # left in the temp folder: KLayout reads it after this call returns
    cmd = build_command(exe, gds, lyp, f.name, lyrdb)
    flags = getattr(subprocess, "DETACHED_PROCESS", 0) if sys.platform == "win32" else 0
    return subprocess.Popen(cmd, creationflags=flags, close_fds=True)
