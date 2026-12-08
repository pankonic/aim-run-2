"""Run-time layer map from the local foundry layer-properties file. No layer numbers live in this repository."""

import xml.etree.ElementTree as ET
from pathlib import Path

LYP_RELATIVE = "AIM_ThickSiN_PDK_Klayout/AIM_ThickSiN_PDK_Klayout/AIM_ThickSiN_PDK.lyp"


def find_lyp(pdk_root: str | Path) -> Path:
    """Locate the .lyp below the PDK root (exact relative path first, then a search)."""
    root = Path(pdk_root)
    direct = root / LYP_RELATIVE
    if direct.is_file():
        return direct
    found = sorted(root.rglob("*.lyp"))
    if len(found) != 1:
        raise FileNotFoundError(f"expected exactly one .lyp under the PDK root, found {len(found)}")
    return found[0]


def load_layer_map(lyp_path: str | Path) -> dict[str, tuple[int, int]]:
    """Parse a KLayout .lyp into {layer name: (layer, datatype)}.

    Group nodes and wildcard sources ('*/*@*') are skipped. A layer name that appears twice with
    different sources is an error; an identical repeat is accepted.
    """
    mapping: dict[str, tuple[int, int]] = {}
    for node in ET.parse(lyp_path).getroot().iter():
        if node.tag not in ("properties", "group-members"):
            continue
        name = (node.findtext("name") or "").strip()
        source = (node.findtext("source") or "").strip()
        if not name or "*" in source:
            continue
        pair_text = source.split("@")[0]
        try:
            layer, datatype = (int(x) for x in pair_text.split("/"))
        except ValueError:
            continue
        pair = (layer, datatype)
        if mapping.get(name, pair) != pair:
            raise ValueError(f"layer name {name!r} defined twice with different sources")
        mapping[name] = pair
    return mapping
