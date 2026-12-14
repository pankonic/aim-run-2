# RUNPLAN: MATLAB FEM reruns at 750 nm film (all runtimes ESTIMATED, NOT MEASURED)

Nothing has been run. MATLAB is at `C:\Program Files\MATLAB\R2026b\bin\matlab` (found on PATH, not launched).
Everything here is `.local/sim/` (git-ignored). The owner's folder `Simulation\fem_dispersion\` is not modified.

## Setup
- Every copy starts with two added lines: `addpath('D:/Development/Photonics/gdsfactory-designs/AIM Run 2/Simulation/fem_dispersion')`
  (solver helpers stay in the owner's folder) and `cd` into `.local/sim/results/` (created), so every CSV, MAT and PNG lands there.
- No PDK input is needed: the scripts model a rectangular core in infinite SiO2 cladding (no oxide thickness, no sidewall angle).
  So no `local_inputs.m` is read or created. Sidewall angle stays an open owner decision (trapezoid mesh not used).
- Command form (one case per MATLAB session, per the crash note in the Dint header). Replace `<ID>` and the script:
  `matlab -sd "D:\Development\Photonics\gdsfactory-designs\AIM Run 2\aim-run-2\.local\sim" -logfile "results\<ID>.log" -batch "<script>"`
  Dint cases select by index: `-batch "run_cases=3; dint_h750"`. (`-wait` behaviour of the Windows launcher not verified; if the shell returns early use `Start-Process -Wait`.)
- Original radii are reused as placeholders: Torres 227.26 / 23.36 um, Zhu NR 233.0 um, RC 255.9 um. They were chosen for FSR at 740/786 nm.
  After R01-R07 give FSR at 750 nm, the owner/ENGINEERING must decide whether to change radii, then rerun the coupling runs with the new radii (edit `ring.R` / `A.R` / `B.R`). Coupling K depends only weakly on radius, so first results are still useful.
- Scan ranges for the Zhu pulley bus widths and Zhu ring-ring gaps are my choices (inference). If `Phase-matched bus width` prints NaN, extend the width list and rerun.

## Runtime estimate method (unmeasured)
No timing exists in the folder. Assumptions: one FEM eigen-solve (`FEM_Ring_Solver_fields`, mesh from `ratioo = 0.6`, roughly 1e4-1e5 edge unknowns) costs 4-30 s, nominal **10 s**.
Solve counts come from the loops:
- `dint_h750`: m0 search about 3-5 solves, then mu = -150..150 step 10 (30 off-centre points; aux: -15..15 step 1, 30 points) at 1-2 solves each: about 50 solves, 8 min nominal.
- `solve_ring_fast` (ring-bus, pulley): about 4 solves per call (secant on m, then bracket). `mode_with_ng` = 3 calls = 12 solves; ring-bus = ring + bus + 2 ng solves = about 18-20 solves; pulley = (1 ring + 7 widths) x 12 = 96 solves.
- ring-ring script uses the older `FEM_Ring_Solver_fields_interp` (steps m by 1 from a guess): count uncertain, assumed 10-20 solves per call, 3 calls x 2 rings.
- Overlap cost: `ring_ring_overlap` does Nphi = 2*ceil(Phi*R/dy)+1 azimuth samples (about 520 main-bus, 170 aux, 380 Zhu rings, dy = 0.2 um), vectorised in chunks of 40; assumed 10-30 s per call, 2 calls per gap.
Real times may be a factor 2-3 either way. Measure R02 (fastest) first and rescale.

## Runs
Script names refer to `.local/sim/`. ID = log and result tag.

| ID | Purpose | Script | Parameters changed (vs original) | Command `-batch` | Outputs in `results/` | Est. min |
|---|---|---|---|---|---|---|
| R01 | D_int Torres main 1.8 um | dint_h750 | height 750; case 1 | `run_cases=1; dint_h750` | Dint_Torres_main_1p8_h750.csv, Dint_summary_Torres_main_1p8_h750.csv, figure_Dint_Torres_main_1p8_h750.png | 8 |
| R02 | D_int Torres aux 1.8 um | dint_h750 | case 2 (R 23.36 um, mu +-15) | `run_cases=2; dint_h750` | same pattern, `..._Torres_aux_1p8_h750` | 8 |
| R03 | D_int Zhu NR 1.8 | dint_h750 | height 750 (was 786); case 3 | `run_cases=3; dint_h750` | `..._Zhu_NR_1p8_h750` | 8 |
| R04 | D_int Zhu NR 2.5 | dint_h750 | case 4 | `run_cases=4; dint_h750` | `..._Zhu_NR_2p5_h750` | 8 |
| R05 | D_int Zhu NR 3.4 | dint_h750 | case 5 | `run_cases=5; dint_h750` | `..._Zhu_NR_3p4_h750` | 8 |
| R06 | D_int Zhu RC 1.5 | dint_h750 | case 6 | `run_cases=6; dint_h750` | `..._Zhu_RC_1p5_h750` | 8 |
| R07 | D_int Zhu RC 1.8 (new case) | dint_h750 | case 7 added (R 255.9, w 1.8, pump 1550) | `run_cases=7; dint_h750` | `..._Zhu_RC_1p8_h750` | 8 |
| R08 | Torres main ring to bus 1 (K, Qe vs gap) | ringbus_torres_main_h750 | height 750; gaps 0.2:0.1:1.0 | `ringbus_torres_main_h750` | ringbus_torres_main_h750.csv, figure_ringbus_torres_main_h750.png | 8 |
| R09 | Torres aux ring to bus 1 | ringbus_torres_aux_h750 | height 750; ring R 23.36; gaps 0.4:0.1:1.0; Qi 0.6e6 (H Methods) | `ringbus_torres_aux_h750` | ringbus_torres_aux_h750.csv, figure | 5 |
| R10 | Torres bus ii, far side of main ring (option A) | ringbus_torres_bus2_h750 | height 750; gaps 0.6:0.1:1.4 (weak drop coupling); bus width stays 1800 nm | `ringbus_torres_bus2_h750` | ringbus_torres_bus2_h750.csv, figure | 8 |
| R11 | Zhu NR to drop bus, pulley, Dev 2 NR 1.8 | pulley_zhuNR_1p8_h750 | ring R 233, w 1800, h 750; bus widths 0.8:0.1:1.4 (kept); Qi 6.48e6, Qe target 3.81e6 (Z Methods p8) | `pulley_zhuNR_1p8_h750` | pulley_zhuNR_1p8_h750.mat, figure_pulley_zhuNR_1p8_h750.png, console table in log | 16 |
| R12 | Zhu NR to drop bus, pulley, Dev 3 NR 3.4 | pulley_zhuNR_3p4_h750 | R 233, w 3400; bus widths 1.4:0.2:2.6; Qi 20.64e6, Qe 3.29e6 | `pulley_zhuNR_3p4_h750` | `..._zhuNR_3p4_h750` | 16 |
| R13 | Zhu RC pump bus, pulley, Dev 2 RC 1.5 | pulley_zhuRC_1p5_h750 | height 750 only (script defaults are this device; Qi 6.75e6, Qe 0.38e6) | `pulley_zhuRC_1p5_h750` | `..._zhuRC_1p5_h750` | 16 |
| R14 | Zhu RC pump bus, pulley, Dev 3 RC 1.8 | pulley_zhuRC_1p8_h750 | w 1800, h 750; bus widths 0.9:0.1:1.5; Qi 6.67e6, Qe 0.25e6 | `pulley_zhuRC_1p8_h750` | `..._zhuRC_1p8_h750` | 16 |
| R15 | Torres ring-ring (main-aux) | ringring_torres_h750 | heights 750; gaps 0.3:0.05:0.6 (as original; compares with the saved 740 nm CSV) | `ringring_torres_h750` | ringring_torres_h750.csv/.mat, figure_ringring_torres_h750_1/_2.png | 15 |
| R16 | Zhu Dev 2 RC-NR | ringring_zhuDev2_h750 | A = RC R 255.9 w 1500; B = NR R 233 w 1800; h 750; lambda 1550; gaps 0.3:0.1:1.0 | `ringring_zhuDev2_h750` | ringring_zhuDev2_h750.csv/.mat, figures | 25 |
| R17 | Zhu Dev 3 RC-NR | ringring_zhuDev3_h750 | A = RC R 255.9 w 1800; B = NR R 233 w 3400; h 750; lambda 1550; gaps 0.3:0.1:1.0 | `ringring_zhuDev3_h750` | ringring_zhuDev3_h750.csv/.mat, figures | 25 |

Notes
- Pulley "wrap angle" outputs: the 0-90 deg scan is inside every pulley script (`theta_deg`), printed as the table "Wrap angle for Q_e" and saved in the MAT file (`th_need`, `Kmap`).
- The Torres second bus (R10) has the same cross-section physics as bus 1 at the same gap and width: if bus ii uses 1800 nm width, R08 already covers gaps 0.6-1.0 um and R10 is optional.
- The Zhu ring-ring J here is `kc*sqrt(FSR_A*FSR_B)`; whether this equals the paper's G/2pi (1.65 GHz Dev 2, 0.73 GHz Dev 3) is not checked (inference only).
- The saved ring-ring result at 740 nm (R15 comparison) sits in the owner's folder; do not overwrite it. Results go only to `.local/sim/results/`.

## Total (nominal 10 s per solve)
Dint 7 x 8 = 56; ring-bus 21; pulley 4 x 16 = 64; ring-ring 65. **Total about 206 min (about 3.4 h), plausible range 1.5-8 h. This EXCEEDS 2 hours.**
Trim options: run order R02 (timing check) -> R01, R03, R05, R06 -> R08, R13, R12 -> R15 -> rest; skip R04 (Zhu 2.5 um is Dev 5, outside ADR-0005), R10 (duplicates R08 at equal width), and coarsen pulley widths to 4 values (halves R11-R14). The minimal set R01-R03, R05-R08, R09, R11-R16 is about 2.5 h.
Runs are independent and could be run in parallel MATLAB sessions if CPU and licence allow (not tested; memory unknown).
