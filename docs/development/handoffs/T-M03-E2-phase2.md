# Handoff T-M03-E2 phase 2: D_int at 750 nm and ring radii (ENGINEERING)

Date: 2026-12-08. Status: REVIEW. All numbers are **simulated (owner MATLAB FEM)**; targets are **inferred (ADVISOR), from owner target + paper ratio**.
Film 750 nm, rectangular core, SiO2 cladding, fundamental TE mode, material models of the owner's code (T-M03-E2). MATLAB was run one case per session
(about 2 minutes each, measured), parameter-edited copies in ignored `.local/sim/`, originals unchanged; no foundry value is involved.

## Targets and rule used
- Torres main ring: 100.0 GHz FSR (owner target). Torres aux ring: the published aux/main FSR ratio of Device 1 (H Methods) times 100 GHz.
- Zhu NR (the comb ring): 100.0 GHz. Zhu RC: the paper's RC/NR FSR ratio of that device (Device 2: 87.9 / 96.9, Z p3; Device 3: about 90 / 100, Z Methods p8 and SI).
- Torres Device 2: its published FSRs (49.86 GHz main, 486.5 GHz aux, H Methods); it is a different FSR regime than the 100 GHz target.
- Radius = c / (2 pi n_g FSR) from the 750 nm n_g of the published-radius run; each radius was confirmed by one more solver run.

## Table 1: reference runs at the published or earlier radii (750 nm film)
| Ring | Width (um) | Radius (um) | FSR (GHz) | n_g | beta2 (ps^2/km) |
|---|---|---|---|---|---|
| Torres main (Dev 1) | 1.8 | 227.26 | 99.310 | 2.11410 | -91.8 |
| Torres aux (Dev 1) | 1.8 | 23.36 | 958.694 | 2.13053 | +2.8 |
| Zhu NR, Dev 2 | 1.8 | 233.0 | 96.878 | 2.11378 | -91.4 |
| Zhu NR, 2.5 um width (not selected) | 2.5 | 233.0 | 97.497 | 2.10035 | -46.9 |
| Zhu NR, Dev 3 | 3.4 | 233.0 | 97.827 | 2.09328 | -3.2 |
| Zhu RC, Dev 2 | 1.5 | 255.9 | 87.792 | 2.12380 | -105.2 |
| Zhu RC, Dev 3 | 1.8 | 255.9 | 88.211 | 2.11373 | -91.8 |
| Torres Dev 2 main (published radius) | 1.8 | 455.02 | 49.611 | 2.11364 | -92.4 |
| Torres Dev 2 aux (published radius) | 1.8 | 46.62 | 483.206 | 2.11805 | -66.9 |
The Zhu radii of 233.0 and 255.9 um are not published: they are the owner's inputs chosen to match the paper's FSRs at the paper's film thickness.

## Table 2: radii for the targets, confirmed by the solver
| Ring | Target FSR (GHz) | n_g (750 nm) | Radius (um) | Confirmed FSR (GHz) | n_g at that radius | Deviation |
|---|---|---|---|---|---|---|
| Torres main (Dev 1) | 100.000 | 2.11410 | 225.692 | 100.000 | 2.11409 | 0.000 % |
| Torres aux (Dev 1) | 969.035 | 2.13053 | 23.111 | 968.868 | 2.13087 | -0.017 % |
| Zhu NR, Dev 2 (1.8 um) | 100.000 | 2.11378 | 225.726 | 99.999 | 2.11379 | -0.001 % |
| Zhu RC, Dev 2 (width as in Z p3) | 90.712 | 2.12380 | 247.664 | 90.711 | 2.12381 | -0.001 % |
| Zhu NR, Dev 3 (3.4 um) | 100.000 | 2.09328 | 227.936 | 99.996 | 2.09337 | -0.004 % |
| Zhu RC, Dev 3 (1.8 um) | 90.000 | 2.11373 | 250.812 | 90.000 | 2.11374 | 0.000 % |
| Torres Dev 2 main (H Methods FSR) | 49.860 | 2.11364 | 452.749 | 49.860 | 2.11364 | 0.000 % |
| Torres Dev 2 aux (H Methods FSR) | 486.500 | 2.11805 | 46.304 | 486.481 | 2.11815 | -0.004 % |
The simulated 750 nm radius for the published FSR is 0.5 % below the published radius for both Torres Device 2 rings (452.749 vs 455.02 and 46.304 vs 46.62 um),
as expected for a thinner film than the paper's 740 nm (n_g is nearly unchanged).

## Notes and limits
- Dispersion: the NR rings are anomalous (negative beta2); the narrow Torres aux ring is normal at this width (positive beta2 for Device 1). beta2 for Zhu NR at the 3.4 um width is near zero (-2.7), as designed for the octave variant.
- These are single-solver estimates without a convergence study; fabrication variation of width, thickness and sidewall angle is not included.
- Not yet run: ring-bus, pulley and ring-ring coupling versus gap at the new radii (next step of phase 2).
- Radii above are inputs for `create_zhu_device` and `create_victor_torres_device` (M04, M05); they replace the published-radius placeholders. They are design inputs, not measured results.
