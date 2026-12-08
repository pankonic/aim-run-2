"""SAX component models and the circuits of the devices (local, JAX on CPU; nothing here is measured).

Fields are in units where a waveguide of length L (um) and group index ng has the phase 2 pi ng L / wl, with a phase offset that places the
resonance of a ring at the pump wavelength. A coupler has a power coupling k2 and the usual 90 degree cross phase. Losses follow from an intrinsic Q.
"""

import jax.numpy as jnp
import sax

C = 299792458.0  # speed of light, m/s


def waveguide(
    wl: float = 1.55, length: float = 100.0, ng: float = 2.1, phi0: float = 0.0, alpha: float = 0.0
):
    """Waveguide: `length` in um, `alpha` the power loss in 1/um; a phase offset `phi0` in radians."""
    phase = 2 * jnp.pi * ng * length / wl + phi0
    s = jnp.exp(-alpha * length / 2) * jnp.exp(-1j * phase)
    return {("in", "out"): s, ("out", "in"): s}


def coupler(k2: float = 0.1):
    """Lossless 2 x 2 coupler with ports a0, a1 (side A) and b0, b1 (side B); a0 to b0 and a1 to b1 are the through paths."""
    t = jnp.sqrt(1 - k2)
    k = -1j * jnp.sqrt(k2)
    return {
        ("a0", "b0"): t,
        ("b0", "a0"): t,
        ("a1", "b1"): t,
        ("b1", "a1"): t,
        ("a0", "b1"): k,
        ("b1", "a0"): k,
        ("a1", "b0"): k,
        ("b0", "a1"): k,
    }


MODELS = {"waveguide": waveguide, "coupler": coupler}


def ring_netlist() -> dict:
    """All-pass ring on a bus: ports in and thru."""
    return {
        "instances": {"dc": "coupler", "ring": "waveguide"},
        "connections": {"dc,b1": "ring,in", "ring,out": "dc,a1"},
        "ports": {"in": "dc,a0", "thru": "dc,b0"},
    }


def zhu_netlist() -> dict:
    """RC ring on bus i, NR ring on bus ii, RC and NR coupled; ports in, thru (bus i) and in2, drop (bus ii)."""
    return {
        "instances": {
            "dc1": "coupler",
            "dc2": "coupler",
            "dc3": "coupler",
            "rcA": "waveguide",
            "rcB": "waveguide",
            "nrA": "waveguide",
            "nrB": "waveguide",
        },
        "connections": {
            "dc1,b1": "rcA,in",
            "rcA,out": "dc2,a0",
            "dc2,b0": "rcB,in",
            "rcB,out": "dc1,a1",
            "dc2,b1": "nrA,in",
            "nrA,out": "dc3,a0",
            "dc3,b0": "nrB,in",
            "nrB,out": "dc2,a1",
        },
        "ports": {"in": "dc1,a0", "thru": "dc1,b0", "in2": "dc3,a1", "drop": "dc3,b1"},
    }


def torres_netlist() -> dict:
    """Main ring on a common bus that also carries the auxiliary ring (coupled to the main ring) and a second bus on the main ring; ports in, thru (bus i), in2, drop (bus ii)."""
    return {
        "instances": {
            "dcm": "coupler",
            "dca": "coupler",
            "dcr": "coupler",
            "dct": "coupler",
            "mA": "waveguide",
            "mB": "waveguide",
            "mC": "waveguide",
            "aA": "waveguide",
            "aB": "waveguide",
        },
        "connections": {
            "dcm,b0": "dca,a1",
            "dcm,b1": "mA,in",
            "mA,out": "dcr,a0",
            "dcr,b0": "mB,in",
            "mB,out": "dct,a0",
            "dct,b0": "mC,in",
            "mC,out": "dcm,a1",
            "dcr,b1": "aA,in",
            "aA,out": "dca,a0",
            "dca,b0": "aB,in",
            "aB,out": "dcr,a1",
        },
        "ports": {"in": "dcm,a0", "thru": "dca,b1", "in2": "dct,a1", "drop": "dct,b1"},
    }


def build(netlist: dict):
    """The SAX circuit function of a netlist."""
    model, _info = sax.circuit(netlist, MODELS)
    return model
