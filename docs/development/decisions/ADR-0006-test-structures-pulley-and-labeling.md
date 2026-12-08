# ADR-0006 — Test-structure band, Zhu NR pulley coupler, die labeling

- Status: APPROVED (owner directive 2026-12-08; OD-21, OD-22 resolved same day)
- Authority: Owner; recorded by ADVISOR

## Owner directive (verbatim, 2026-12-08)
"for the AIM_RUN_2.gds die ill need mayabe the top 10% or however much space itll take for some
test structures, ill need straight waveguides (straight throughs) for loss characterization, and
also some single rings wwith and without pulley couplers. Also for the zhu design ill want a pulley
coupler on the NR (Nonlinear Ring) specifically that one. Also for the labeling of rows on the die
will want to have the bottom row be roww 1, and for each row each device is lettered A to however
many, and for each device since there will be two waveuides since ttwo rings, each ill have an "i"
or "ii" so for example the first dfefice in row 1 will have 2 waveguides on the left, 1Ai and 1Aii,
and same on the right hand side."

## Decision
1. Test-structure band on `AIM_RUN_2.gds`: at the top of the die, about 10% of the height, sized
   to what the structures need (M07 reports the actual size). The remaining area keeps the
   top-half / bottom-half family split (ADR-0004), below the band. Contents:
   - straight-through waveguides (edge coupler to edge coupler) for loss characterization;
   - single rings with a pulley coupler;
   - single rings with a point (straight-bus) coupler.
   Counts, radii, widths and gaps are set in the M06 sweep plan.
2. Zhu devices: the NR (nonlinear ring) to drop-bus coupler is a pulley coupler. The RC to pump-bus
   coupler follows the paper (pulley for ring devices, SI Sec. III.B) unless M04 shows a reason to
   change it; any change goes to ADVISOR.
3. Labeling (matches `CLAUDE.md` §7):
   - rows numbered from 1 at the bottom, increasing upward;
   - devices in a row lettered A, B, ..., Z, AA, ... left to right;
   - each bus gets `i` or `ii`; a label sits next to every physical facet coupler, on both the
     left and right edge (e.g. first device in row 1: `1Ai`, `1Aii` on the left and `1Ai`, `1Aii`
     on the right);
   - single-bus devices (Torres reference, single rings, straight-throughs) carry `i` only;
   - bus mapping: Zhu i = pump/through bus (RC), ii = drop bus (NR); Torres i = common bus,
     ii = main-ring drop bus (option A).
   Internal port names are unique and encode row, device, bus and side.

## Resolved (owner, 2026-12-08: "for the test rows yes do a T prefix, and 22L yes straaight-throughs")
- OD-21: test-band rows use a `T` prefix, numbered from the bottom of the band (`T1`, `T2`, ...);
  labels such as `T1Ai`. Device row numbers start at 1 at the die bottom and are unaffected.
- OD-22: `ZHU.gds` and `VICTOR_TORRES.gds` also carry a few straight-throughs for loss reference
  (count and placement set in M06/M07).

## Consequences
The test band takes facet slots on both edges (one coupler per bus end), reducing device capacity
on `AIM_RUN_2.gds` by its share. M07 reports the trade-off.
