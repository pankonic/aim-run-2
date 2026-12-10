"""The ONLY place in layout/ that holds design values: it reads them from configs/ (see layout/configfile.py).

These are the reference parameter sets that make every public factory build with no arguments. Each value carries its label in the
config file: published (paper and page or figure), simulated (run id), owner, assumed, or placeholder (not a design value). The
Torres and Zhu reference sets are the Device 1 and Device 2 tables of configs/victor_torres.toml and configs/zhu.toml, written once.
Nothing here is a foundry rule: rule values come only from the active PDK through constraints.py.
"""

from layout.configfile import load

_PLAIN = load("defaults")

# Names of the design files (configs/zhu.toml, configs/victor_torres.toml) -> argument names of the device factories: the one place
# where the two vocabularies meet. Keys not listed keep their name.
TORRES_NAMES = {
    "main_ring_radius": "main_radius",
    "aux_ring_radius": "aux_radius",
    "main_ring_width": "main_width",
    "aux_ring_width": "aux_width",
    "main_ring_to_aux_ring_gap": "gap_ring_ring",
    "main_ring_to_main_bus_gap": "gap_main_bus",
    "aux_ring_to_main_bus_gap": "gap_aux_bus",
    "main_ring_to_second_bus_gap": "gap_second_bus",
}
ZHU_NAMES = {
    "nr_ring_radius": "nr_radius",
    "rc_ring_radius": "rc_radius",
    "nr_ring_width": "nr_width",
    "rc_ring_width": "rc_width",
    "rc_ring_to_nr_ring_gap": "gap_rc_nr",
    "rc_ring_to_rc_bus_gap": "rc_bus_gap",
    "nr_ring_to_nr_bus_gap": "nr_bus_gap",
    "nr_bus_wrap_angle": "nr_wrap_angle",
    "rc_bus_wrap_angle": "rc_wrap_angle",
}
INFORMATION_KEYS = (  # published values kept in the design files for reference; the factories do not take them
    "main_ring_fsr_ghz",
    "aux_ring_fsr_ghz",
    "published_shift_ghz",
    "published_g_ghz",
)


def arguments(table: dict, names: dict[str, str]) -> dict:
    """The factory arguments of a design table: renamed with `names`, information keys left out."""
    return {names.get(k, k): v for k, v in table.items() if k not in INFORMATION_KEYS}



def _set(names: tuple[str, ...], *tables: dict) -> dict:
    """The entries of `names` from the first table that holds them, in the order of `names`."""
    return {n: next(t[n] for t in tables if n in t) for n in names}


def _present(table: dict) -> dict:
    return {k: v for k, v in table.items() if v is not None}  # None = value from the active PDK


EDGE_COUPLER = {**_present(_PLAIN["coupler"]), **_PLAIN["edge_coupler"]}
RING_HEATER = {**_PLAIN["ring_heater"], **_present(_PLAIN["heater"])}
RESONATOR = _PLAIN["resonator"]
_TORRES = arguments(load("victor_torres")["design1"], TORRES_NAMES)
_ZHU = arguments(load("zhu")["design1"], ZHU_NAMES)
TORRES_DEV1 = _set(
    (
        "main_radius",
        "aux_radius",
        "main_width",
        "aux_width",
        "gap_ring_ring",
        "gap_main_bus",
        "gap_aux_bus",
        "bus_width",
        "second_bus",
        "gap_second_bus",
        "second_bus_width",
    ),
    _TORRES,
)
ZHU_DEV2 = _set(
    (
        "nr_radius",
        "rc_radius",
        "nr_width",
        "rc_width",
        "gap_rc_nr",
        "rc_bus_gap",
        "rc_bus_width",
        "nr_bus_gap",
        "nr_bus_width",
        "nr_wrap_angle",
        "rc_wrap_angle",
        "rc_bus_coupling",
        "rc_bus_ii_clearance",
        "bend_radius",
    ),
    _ZHU,
)
BUS = _PLAIN["bus"]
HEATER_SETTINGS = _PLAIN["heater"]
COUPLER_SETTINGS = _PLAIN["coupler"]
CROSSING = _PLAIN["crossing"]
PULLEY_COUPLER = _PLAIN["pulley_coupler"]
