"""Inputs of the SAX analysis, every value labeled: published (paper, page), simulated (FEM at 750 nm), assumed, or design target.

Nothing here is measured. Rule values of the foundry never appear here.
"""

LAMBDA0 = 1.55  # um, pump wavelength (owner value)
Q0_SWEEP = (
    1e6,
    3e6,
    10e6,
)  # assumed value: intrinsic Q is unknown for the process, so three values are swept

# Zhu devices: ring radii (um, simulated at 750 nm for the 100 GHz target), group indices (simulated), external Q targets (published Z Methods p8)
ZHU = {
    "design1": {
        "nr": {
            "radius": 225.726,
            "ng": 2.1138,
            "qe": 3.81e6,
        },  # simulated radius and ng; published Qe, Z Methods p8
        "rc": {
            "radius": 247.664,
            "ng": 2.1238,
            "qe": 0.38e6,
        },  # simulated radius and ng; published Qe, Z Methods p8
        "published_g_ghz": 1.65,  # published: Z Methods p8 (G / 2 pi)
    },
    "design2": {
        "nr": {
            "radius": 227.936,
            "ng": 2.0934,
            "qe": 3.29e6,
        },  # simulated radius and ng; published Qe, Z Methods p8
        "rc": {
            "radius": 250.812,
            "ng": 2.1137,
            "qe": 0.25e6,
        },  # simulated radius and ng; published Qe, Z Methods p8
        "published_g_ghz": 0.73,  # published: Z Methods p8 (G / 2 pi)
    },
}
# Torres devices: radii (um, published H Methods p9), ng (simulated, about the same for both rings), external Q targets (published H Methods p9; the
# second bus equals the main bus, a design choice)
TORRES = {
    "design1": {
        "main": {"radius": 227.26, "ng": 2.12, "qe": 1.5e6},
        "aux": {"radius": 23.36, "ng": 2.12, "qe": 50e6},
        "bus2_qe": 1.5e6,
        "published_shift_ghz": 0.735,  # published: H Methods p9 (measured resonance shift)
    },
    "design2": {
        "main": {"radius": 455.02, "ng": 2.12, "qe": 2.5e6},
        "aux": {"radius": 46.62, "ng": 2.12, "qe": 60e6},
        "bus2_qe": 2.5e6,
        "published_shift_ghz": 0.44,  # published: H Methods p9 (measured resonance shift)
    },
}
# Loss budget (assumed values, none measured)
PROPAGATION_DB_PER_CM = 0.5  # assumed value
BEND_DB_PER_90 = 0.005  # assumed value
FACET_DB = 3.0  # assumed value: loss of one facet coupler
CROSSING_DB = 0.01  # assumed value: loss of one metal crossing of a bus
# Test-band single rings: power coupling K of the point couplers for the calibration spacings, nearest simulated case (1.8 um ring, radius near 227 um)
# as (spacing in um, Qe in millions)
POINT_QE_TABLE = (
    (0.4, 1.33),  # simulated value: Torres main ring, FEM at 750 nm
    (0.5, 3.50),  # simulated value
    (0.6, 9.23),  # simulated value
    (0.8, 63.5),  # simulated value
    (1.0, 433.0),  # simulated value
)
PULLEY_K_TARGET = 0.0032  # simulated value: power coupling the Zhu Dev 2 NR pulley reaches at its design wrap (FEM at 750 nm)
