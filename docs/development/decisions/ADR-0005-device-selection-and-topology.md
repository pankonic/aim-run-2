# ADR-0005 — Device selection, bus topology and facet edges

- Status: APPROVED
- Date: 2026-12-08
- Authority: Owner (OD-16, OD-18, OD-19, 2026-12-08); recorded by ADVISOR

## Owner answers (verbatim)
- OD-19: "Do 2, and 3 for OD-19"
- OD-18: "OD-18 do A for now"
- OD-16: "only left and right"

## Decision
1. Zhu family: reproduce Device 2 (high-power ultra-broadband; published NR 96.9 GHz, RC 87.9 GHz)
   and Device 3 (octave-spanning; ~100 / 90 GHz) as two separate sub-families. Their widths, FSRs
   and coupling targets are never mixed. Devices 1, 4 and 5 are out of scope.
2. Torres-Company family: Device 1 (published main FSR 99.79 GHz). ADVISOR reading: this follows
   from the owner's ~100 GHz target; Device 2 (50 GHz) is out of scope. Owner may override.
   - Reference variant: published single common bus (bus i) coupled to main and aux rings.
   - Dual-bus variant, option A ("for now"): keep bus i as published; add bus ii on the far side
     of the main ring, coupled to the main ring only (main-ring drop port). Bus ii gap is a sweep
     parameter. This is a modified device, never presented as published.
3. Buses per device and facet couplers (one coupler per bus end):
   | Variant | Buses | Facet couplers |
   |---|---|---|
   | Zhu Dev 2 / Dev 3 | 2 (i = pump/through on RC; ii = drop on NR) | 4 |
   | Torres reference | 1 (i = common bus) | 2 |
   | Torres dual-bus A | 2 (i = common bus; ii = main-ring drop) | 4 |
4. Facets on the left and right die edges only. Top and bottom edges carry no optical couplers;
   they are available for heater pads and electrical routing.
5. Heaters: one independent heater per ring on every variant (owner directive 2026-12-08).

## Consequences
- Facet capacity (`CLAUDE.md` §7 estimate): about 66 couplers per side, so at most about 33
  four-coupler devices per full die before calibration structures, routing and pad limits. For
  `AIM_RUN_2.gds` each half gets roughly half. Real numbers come from M07.
- Option A is revisited only by a new owner decision.
