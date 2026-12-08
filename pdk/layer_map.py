"""Run-time layer map from the local foundry layer-properties file. No layer numbers live in this repository."""

import xml.etree.ElementTree as ET
from pathlib import Path

from gdsfactory.technology import LayerMap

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


# Generic layer names the layout/ code uses, mapped to this PDK's level names (names only, no numbers).
GENERIC_ALIASES = {
    "WG": "ZNAM",
    "HEATER": "HMAM",
    "VIA": "HVAM",
    "PAD": "HLAM",
    "PAD_OPEN": "PAAM",
    "DICING": "DIAM",
    "LABEL": "Text",
}


def make_layer_map(mapping: dict[str, tuple[int, int]], aliases: dict[str, str] | None = None):
    """A LayerMap enum from {name: (layer, datatype)} plus generic aliases whose target exists in `mapping`."""
    aliases = GENERIC_ALIASES if aliases is None else aliases
    full = dict(mapping)
    for generic, target in aliases.items():
        if target in mapping and generic not in full:
            full[generic] = mapping[target]
    return LayerMap("AIMLayers", full)
