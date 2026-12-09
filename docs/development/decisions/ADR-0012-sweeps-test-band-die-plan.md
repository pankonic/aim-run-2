# ADR-0012: Sweep plan, coupling targets, test band and die variants (first pass)

- Status: APPROVED by ADVISOR under owner delegation (2026-12-08). The owner reviews it again in
  the second pass through M06 to M09 before any release.
- Authority: Owner directive (verbatim below) delegating M06 to M08 decisions to ADVISOR.

## Owner directive (verbatim, 2026-12-08)
"for zhu 2 and 3 do the same idea as the victor torres sweep for now. the couple strength use thes
paper foor both designs and decide that, i think one paper specificies maybe in the zhu that one
ring needs to be slightly over couped but I could be mistaken on that, so verify to help with your
decision.
For the ai run 2 .gds, put a couple straight throughts, and rsingle rings you decide on the test
strucutres based on what would be useful for experimental testing aand characterization.
try and do equal spacing for the victor torres and zhu on the final die if it caant be equaal thats
okay, maybe maybe 1 or 2 versions of AIM_RUN_2.gds with differnt variations that are reaasonable,
and explain what they are and why if you need to do thaat.
do the recommended spaacing as to whaat AIM's pdk recommends.
for M07, 8 you figure eit out.
once you don all this we can go through steps M06 to 9 again aafter youu figure everrthing out
yourself the first time."

## 1. Coupling targets (verified in the papers)
| Device | Ring | Q0 (published) | Qe (published) | Regime | Source |
|---|---|---|---|---|---|
| Zhu Dev 2 | NR (1.8 um) | 6.48 M | 3.81 M | slightly over-coupled (Qe below Q0, ratio about 1.7) | Z Methods p8; Fig. 2b |
| Zhu Dev 2 | RC (1.5 um) | 6.75 M | 0.38 M | strongly over-coupled | Z Methods p8; Z p3 text |
| Zhu Dev 3 | NR (3.4 um) | 20.64 M | 3.29 M | over-coupled (ratio about 6) | Z Methods p8 |
| Zhu Dev 3 | RC (1.8 um) | 6.67 M | 0.25 M | strongly over-coupled | Z Methods p8 |
| Torres Dev 1 | main | about 14 M | 1 to 2 M | over-coupled | H Methods p9 |
| Torres Dev 1 | aux | 0.6 M | 50 M | strongly under-coupled | H Methods p9 |
| Torres Dev 2 | main | about 10 M | 2 to 3 M | over-coupled | H Methods p9 |
| Torres Dev 2 | aux | about 4 M | 60 M | strongly under-coupled | H Methods p9 |

Inter-ring coupling: Zhu G/2pi = 1.65 GHz (Dev 2) and 0.73 GHz (Dev 3), Z Methods p8. Zhu also
states the design rule "we typically set kappa_RC >> kappa_NR" (Z p2). The owner's recollection is
correct: the Zhu Dev 2 NR is slightly over-coupled, and the RC is strongly over-coupled.

Decision: every bus coupler is designed for the published **Qe** (the external coupling rate), not
the published gap. The papers used other films (Zhu 786 nm, Helgason 740 nm). At 750 nm the same
gap gives different coupling, so the gap that reproduces each published Qe is taken from the 750 nm
coupling-versus-gap table (simulated). The intrinsic Q of the AIM process is unknown, so the regime
(over/under-coupled) is reproduced only if AIM's Q0 is similar. The test band measures it (section 4).

## 2. Spacing policy (owner: follow AIM's recommended spacing)
- Every waveguide gap on the die (bus, pulley and ring-ring) is at or above the AIM PDK
  *recommended* waveguide spacing (rule value in local configuration only). Nothing goes down to the
  hard minimum, and no recommended-space waiver is needed. This replaces OD-13's allowance for sweep
  points below the recommended spacing.
- Consequences, checked locally against the rule:
  - The published Torres main-bus gaps are replaced by the 750 nm coupling-matched gaps for the
    published Qe, which also satisfy the spacing policy.
    This keeps the papers' coupling strength while following AIM. The owner's "keep the paper
    parameters" is honored for radii, widths and the ring-ring gap.
  - If a published-coupling gap is not allowed by the spacing policy, the sweep starts at the smallest
    allowed gap (taken at run time from the active PDK, never written in tracked text) and the
    reached coupling is reported.
  - Pulley couplers recover strong coupling with a longer wrap or another bus width instead of a
    smaller gap.

## 3. Sweeps (M06): one row per device, ring-ring gap swept
| Row family | Fixed (published or coupling-matched) | Swept |
|---|---|---|
| Torres Dev 1, two-bus | radii, widths (paper); bus gaps for the published Qe; top bus at the main-bus Qe (drop) | ring-ring gap, includes 450 nm |
| Torres Dev 2, two-bus | as above for Dev 2 | ring-ring gap, includes 450 nm |
| Zhu Dev 2 | widths (paper); 750 nm radii for the 100 GHz target; RC point coupler and NR pulley for the published Qe | ring-ring gap, includes the value closest to the published G that respects the spacing policy |
| Zhu Dev 3 | as above for Dev 3 | ring-ring gap, as above |
- The number of devices per row comes from the capacity study (T-M07-E0). The gap values are evenly
  spaced, with the reference value placed in the middle of the row.
- Top-bus coupling for the Torres option A: Qe equal to the main-bus Qe (a symmetric drop),
  recorded as a design choice, not a published value.

## 4. Test band (top of AIM_RUN_2.gds, about 10 %): what and why
1. Straight-throughs, 3 at the bus width: fiber alignment and the facet-to-facet insertion loss
   reference (the edge-coupler loss is taken from these).
2. Propagation-loss set: 3 straight-throughs of different lengths with equal bend counts
   (folded), so that loss per cm separates from coupler loss.
3. Metal-crossing set: straight-throughs with 0, 10 and 20 pad-metal crossings (ADR-0009). This
   measures the loss of the heater leads that cross the buses.
4. Intrinsic-Q rings: single NR-type rings (1.8 um and 3.4 um widths, 100 GHz radius), each
   strongly under-coupled (point coupler, large gap). Q0 of the AIM process sets whether every
   device lands in its intended regime.
5. Coupling-calibration rings: the same single ring with point couplers at 3 gaps and with a
   pulley at 2 wrap angles. These measure Qe against gap and wrap, checking the simulated table
   (and they are the "single rings with and without pulley" of ADR-0006; Zhu's own Device 1 is
   this waveguide-coupled NR reference).
6. Heater-efficiency ring: one single ring with the standard heater and pads, to measure the tuning
   efficiency (resonance shift per mW).
All test structures use straight horizontal buses at the 127 um pitch, labeled with the T prefix.

## 5. Die variants
- **ZHU.gds** and **VICTOR_TORRES.gds** (development dies, never exported): the whole die holds the
  family's rows (section 3), repeated where capacity allows, plus 2 straight-throughs per die
  (ADR-0006).
- **AIM_RUN_2.gds**: test band at the top; the rest is split as equally as capacity allows
  between Torres and Zhu. Two variants are built for the owner's choice:
  - **V1 Balanced**: 4 rows, Torres Dev 1, Torres Dev 2, Zhu Dev 2, Zhu Dev 3, with equal height
    shares. Every published device is represented.
  - **V2 100 GHz focus**: drops Torres Dev 2, which is about 50 GHz with a ring twice as large and
    uses the most area. That area gives a second Zhu Dev 2 row and a second Torres Dev 1 row
    (repeats for fabrication variation), plus a Torres Dev 1 single-bus paper-reference row. Every
    device matches the owner's 100 GHz target.
  Both keep Torres and Zhu as equal as capacity allows, and report the actual split.

## 6. M07 and M08 approach
- M07: capacity study per row family (T-M07-E0, extended to all four families). Constrained
  placement around native gdsfactory routing (`route_bundle`/`route_single`), several arrangements
  compared, rejection report, unique 127 um facet slots, labels `1Ai`... and `T1Ai`, manifests for
  all three dies.
- M08: GDS readback with KLayout; the full official DRC on all three dies (no recommended-space
  markers expected, after section 2); manifest-versus-GDS label check; connectivity and heater net
  checks; route crossing and overlap checks; die- and device-scale previews; verification report with
  tool versions, deck revision and checksums.
- M09: everything is prepared, but the foundry export macro is not run and nothing is released
  until the owner approves (reserved).

## Consequences
OD-13 is narrowed: no sweep point below the recommended spacing. The bus gaps become simulated
(coupling-matched) values, labeled as such in `designs/`. The test band calibrates the two biggest
unknowns: the AIM intrinsic Q and the real coupling against gap.

## Amendment 1 2026-12-08 (owner): V1 is the submission
Asked which variant suits a chip meant "basically to try and recreate the results of those two
papers", ADVISOR recommended V1, because only V1 carries all four published devices. The owner
answered: "okay lets do V1 then". `AIM_RUN_2.gds` is the V1 Balanced die; V2 is retired. A Torres
Device 1 single-bus reference row (the published topology) is added to V1 when height allows.
