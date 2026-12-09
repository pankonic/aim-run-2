"""The ONLY place in layout/ that holds design values.

These are the reference parameter sets that make every public factory build with no arguments. Each value carries its label:
published (paper and page or figure), simulated (run id), owner, assumed, or placeholder (not a design value). Published values
are the paper's own: Torres Device 1 uses the paper's radii for a 740 nm film, not the 750 nm simulated radii; those live in
designs/ and override these. Nothing here is a foundry rule: rule values come only from the active PDK through constraints.py.
"""

EDGE_COUPLER = {
    "tip_width": 0.2,  # owner value
    "length": 300.0,  # owner value
    "bus_width": 1.8,  # assumed value
    "access_length": 20.0,  # assumed value
    "label_offset": 15.0,  # assumed value
    "text_pixel": 4.0,  # assumed value: pixel size of the printed label text (characters are five pixels high)
    "text_offset": 25.0,  # assumed value: distance of the printed text above the coupler axis
    "text_piece_max": 40.0,  # assumed value: largest size of one printed character piece; larger waveguide pieces are rings and buses
    "text_pixel_tight": 2.0,  # assumed value: pixel size of the printed label text when the coupler pitch is too small for the normal size
    "text_start": 40.0,  # assumed value: distance of the printed text from the die edge
}
RING_HEATER = {
    "layers": {
        "heater": "HEATER",
        "via": "VIA",
        "line": "PAD",
        "opening": "PAD_OPEN",
    },  # assumed value: generic level names
    "radius": 100.0,  # placeholder (not a design value)
    "ring_width": 1.8,  # placeholder (not a design value)
    "lead_direction": "up",  # assumed value
    "via_array": (4, 4),  # assumed value: contact array per terminal
    "pad_clearance": 20.0,  # assumed value: gap between the ring outer edge and the pad edge
    "lead_margin": 6.0,  # assumed value: straight lead run kept before the 45-degree fan-out
    "pad_standoff": 12.0,  # assumed value: extra room between arc end, fan-out and pad for small rings
    "max_opening_deg": 90.0,  # assumed value: widest opening of the heater arc
    "heater_offset": 0.0,  # assumed value: heater centred on the ring
}
RESONATOR = {
    "kind": "ring",
    "radius": 100.0,  # placeholder (not a design value)
    "width": 1.8,  # placeholder (not a design value)
    "straight_length": 0.0,  # placeholder (not a design value)
}
TORRES_DEV1 = {  # Helgason Device 1, reference topology (H = Helgason et al., DOI 10.1038/s41566-023-01280-3)
    "main_radius": 227.26,  # published: H Methods PDF p9 (740 nm film; the 750 nm simulated radius lives in designs/)
    "aux_radius": 23.36,  # published: H Methods PDF p9 (740 nm film; the 750 nm simulated radius lives in designs/)
    "main_width": 1.8,  # published: H Methods PDF p9
    "aux_width": 1.8,  # published: H Methods PDF p9
    "gap_ring_ring": 0.45,  # published: H Methods PDF p9 (edge-to-edge assumed)
    "gap_main_bus": 0.415,  # simulated: gap for published Qe at 750 nm (Helgason Methods p9; the paper gives 0.30 at 740 nm)
    "gap_aux_bus": 0.825,  # simulated: gap for published Qe at 750 nm (Helgason Methods p9; the paper gives 0.67 at 740 nm)
    "bus_width": 1.8,  # simulated: bus width of the coupling runs, equal to the ring width (the paper gives no bus width)
    "second_bus": True,  # owner: a bus for each ring, bottom bus i couples both rings, top bus ii the main ring only
    "gap_second_bus": 0.415,  # simulated: same Qe as the main bus (symmetric drop), design choice
    "second_bus_width": None,  # same as bus_width
}
ZHU_DEV2 = {  # Zhu Device 2, high-power ultra-broadband (Z = Zhu et al., DOI 10.1038/s41377-026-02186-9)
    "nr_radius": 225.726,  # simulated: FEM ring solver, 750 nm film (the paper gives FSRs, not radii)
    "rc_radius": 247.664,  # simulated: FEM ring solver, 750 nm film (the paper gives FSRs, not radii)
    "nr_width": 1.8,  # published: Z p3
    "rc_width": 1.5,  # published: Z p3
    "gap_rc_nr": None,  # the smallest allowed gap of the active PDK, resolved when the device is built
    "rc_bus_gap": 0.9,  # simulated: FEM pulley scan, 750 nm film; wrap reaches the published Qe
    "rc_bus_width": 1.3,  # simulated: FEM pulley scan, 750 nm film
    "nr_bus_gap": 1.0,  # simulated value: FEM pulley scan, 750 nm film; wrap reaches the published Qe
    "nr_bus_width": 1.4,  # simulated: FEM pulley scan, 750 nm film
    "nr_wrap_angle": 34.5,  # simulated: FEM pulley scan, first angle where K reaches the target (transitions not modelled)
    "rc_wrap_angle": 44.0,  # simulated: FEM pulley scan, first angle where K reaches the target (transitions not modelled)
    "rc_bus_coupling": "pulley",  # owner: pulley for both devices
    "rc_bus_ii_clearance": 50.0,  # assumed value: keeps the RC away from bus ii
    "bend_radius": 60.0,  # assumed value: Euler transition radius of the pulley buses
}
# Shared assumed settings. None = take the value from the active PDK's assumptions (they stay in the ignored local configuration).
BUS = {
    "overhang": 50.0,  # assumed value: bus length beyond the outermost ring edge
    "headroom": 8.0,  # assumed value: least distance of an uncoupled bus to a ring
}
HEATER_SETTINGS = {
    "via_array": (4, 4),  # assumed value
    "pad_clearance": 20.0,  # assumed value
    "lead_margin": 6.0,  # assumed value
    "pad_standoff": 12.0,  # assumed value
    "max_opening_deg": 90.0,  # assumed value
    "heater_width": None,  # active PDK assumption
    "pad_size": None,  # active PDK assumption
    "pad_pitch": None,  # active PDK assumption
}
COUPLER_SETTINGS = {
    "tip_width": 0.2,  # owner value: inverse-taper tip
    "length": 300.0,  # owner value: taper length
    "access_length": 20.0,  # assumed value
    "facet_overlap": None,  # active PDK assumption
    "dicing_margin": None,  # active PDK assumption
    "label_offset": 15.0,  # assumed value
}
CROSSING = {
    "bridge_clearance": 10.0,  # assumed value: heater height above the waveguide unknown
    "coupling_margin": 5.0,  # assumed value
    "straight_extra": 3.0,  # assumed value
}
PULLEY_COUPLER = {
    "radius": 100.0,  # placeholder (not a design value)
    "ring_width": 1.8,  # placeholder (not a design value)
    "bus_width": 1.4,  # placeholder (not a design value)
    "gap": 0.6,  # placeholder (not a design value)
    "coupling_angle": 30.0,  # placeholder (not a design value)
    "wg_length": 200.0,  # placeholder (not a design value)
    "bend_radius": 60.0,  # placeholder (not a design value)
}
