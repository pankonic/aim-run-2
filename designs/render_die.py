"""Render a die GDS to a PNG with the official layer properties (read from the local PDK at run time), headless.

Run: `uv run python designs/render_die.py AIM_RUN_2_V1_ROUTED [copy_to_folder]`. Writes `out/review/die_<name>.png`; with a folder argument
the image is copied there too (the folder is given at run time and is never stored in the repository). The image is not opened here.
"""

import shutil
import sys
from pathlib import Path

from klayout import lay

from aim_run2_pdk.config import load_config

ROOT = Path(__file__).resolve().parents[1]
SIZE = (2400, 3400)  # assumed value: image size in pixels (die aspect about 3 : 4)


def render(name: str, copy_to: Path | None = None) -> Path:
    gds = ROOT / "out" / "designs" / f"{name}.gds"
    png = ROOT / "out" / "review" / f"die_{name}.png"
    png.parent.mkdir(parents=True, exist_ok=True)
    lyp = next(Path(load_config()["AIM_PDK_ROOT"]).rglob("AIM_ThickSiN_PDK.lyp"))
    view = lay.LayoutView()
    view.load_layout(str(gds), True)
    view.load_layer_props(str(lyp))
    view.set_config("text-visible", "true")
    view.max_hier()
    view.zoom_fit()
    view.save_image(str(png), *SIZE)
    if copy_to is not None:
        copy_to.mkdir(parents=True, exist_ok=True)
        shutil.copy2(png, copy_to / png.name)
    return png


if __name__ == "__main__":
    print(render(sys.argv[1], Path(sys.argv[2]) if len(sys.argv) > 2 else None))
