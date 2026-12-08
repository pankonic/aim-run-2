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

## Addendum: coupling-versus-gap runs at the 750 nm radii (predicted, FEM; not measured)
Ten cases, one at a time (2 concurrent at most, free RAM above 4 GB). Predicted values; the model covers the fundamental TE mode only.

Ring to bus, point coupling (swept spacing in um; Qe in millions; kex/2pi in MHz). Rows are the swept values in order:

| case | sweep (um) | Qe | kex |
|---|---|---|---|
| Torres main ring, common bus | 0.2, 0.4, 0.6, 0.8, 1.0 | 0.19, 1.33, 9.2, 63.5, 433 | 1007, 145, 20.8, 3.0, 0.44 |
| Torres aux ring, common bus | 0.4, 0.6, 0.8, 1.0 | 0.83, 5.8, 39.7, 270 | 232, 33.2, 4.8, 0.71 |
| Torres second bus, main ring | 0.6, 0.8, 1.0, 1.2, 1.4 | 9.2, 63.5, 433, 2922, 19587 | n/a |

Ring to ring (field coupling kappa):

| case | sweep (um) | kappa |
|---|---|---|
| Torres | 0.3, 0.5, 0.6 | 0.068, 0.026, 0.016 |
| Zhu Dev 2 | 0.3, 0.5, 0.7, 1.0 | 0.145, 0.055, 0.021, 0.0051 |

Pulley couplers: the map is bus width x edge-to-edge spacing x wrap angle. The two cells closest to the target coupling K per case (values: bus width um / spacing um / wrap deg):

| case | K target | closest | second closest |
|---|---|---|---|
| Zhu Dev 2 RC | 0.0353 | 1.0 / 0.4 / 88.5 | 1.4 / 0.6 / 58.5 |
| Zhu Dev 3 RC | 0.0540 | 1.3 / 0.4 / 29 | 1.5 / 0.7 / 35 |
| Zhu Dev 2 NR | 0.00319 | 1.1 / 0.6 / 58.5 | 0.8 / 0.5 / 65 |
| Zhu Dev 3 NR (multimode) | 0.00369 | 2.4 / 0.3 / 21.5 | 2.2 / 0.4 / 46.5 |

Many width, spacing and angle combinations reach the same K; the choice is a design decision (gap-first sweeps, fabrication-friendly gap).

Dev 3 (3.4 um ring) reruns: the first runs failed because the owner's solver keeps the two modes nearest the target and sorts them into TE and TM; for the multimode wide ring both were TE, so the TM field struct was missing. A modified COPY of the solver (`.local/sim/solver_mod`, the owner's original is untouched) solves six modes and takes the fundamental TE as the TE-dominant mode with the highest n_eff. Mode record: pulley case selected mode 1, n_eff 1.86497 at the first solve (1.86106 at the target wavelength), TE polarization fraction 0.895, the other TE modes have n_eff between 1.58 and 1.83 (highest 1.827), TM best 1.824; ring-ring case (RC 1.8 um in that pair) selected n_eff 1.83469, polarization fraction 0.836, next TE 1.739. Identification is by highest n_eff within the TE family; a lateral node count was not computed. The earlier dispersion run for this ring reported n_eff 1.86105 at 1549.6 nm, equal to the selected mode, so it used the same fundamental and the radius result stands.
Warning: the 3.4 um ring is multimode, and the pulley can phase-match or couple to a higher-order mode that this model does not include.

## Addendum: J versus the paper's G/2pi, and the 735 MHz re-check (750 nm film, predicted)
Definition used by the script: J/2pi = kc * sqrt(FSR_A * FSR_B) / (2 pi), with kc the field coupling of the ring pair. Rings: NR 225.726 um (FSR 100.0 GHz) and RC 247.664 um (FSR 90.7 GHz) for Zhu Dev 2; Torres main 225.692 um and aux 23.111 um (FSR about 100 GHz and 970 GHz).

| case | ring-ring spacing (um) | J/2pi (GHz) |
|---|---|---|
| Zhu Dev 2 | 0.30, 0.40, 0.50, 0.60, 0.70, 1.00 | 2.20, 1.36, 0.84, 0.52, 0.32, 0.078 |
| Torres | 0.30, 0.40, 0.45, 0.50, 0.60 | 3.39, 2.10, 1.655, 1.31, 0.81 |

- Zhu: the paper's G/2pi for Dev 2 is 1.65 GHz (assuming it is the same quantity as this J/2pi, which is not proven). The model reaches it at a ring-ring spacing of about 0.36 um (log interpolation), so a spacing at the recommended minimum or above gives a smaller J/2pi than the paper's G; a larger coupling would then have to come from the geometry of the coupling region, not from the spacing.
- Torres: at 0.45 um J/2pi = 1.655 GHz, 2.25 times the measured 735 MHz (the same ratio as the 740 nm run). J/2pi reaches 0.735 GHz at a spacing of about 0.63 um (extrapolated from 0.60). The 735 MHz is a measured resonance shift; reading it as J/2pi is an interpretation (see H735.md). The discrepancy stays open: possible causes are the film or sidewall model, the effective fabricated spacing, and a measurement that did not reach zero detuning.
