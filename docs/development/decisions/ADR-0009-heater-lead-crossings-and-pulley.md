# ADR-0009 — Heater-lead crossings over buses; native pulley couplers

- Status: APPROVED (ADVISOR 2026-12-08, plan review M04 D1/D3, M05 D2)
- Authority: ADVISOR (routine design decision within approved scope); owner informed

## Context
With facets on the left and right only (ADR-0005) and pads above/below, every two-bus device
(Zhu; Torres option A) has buses spanning the full device width on both sides of the rings, so at
least one heater lead per device must cross a bus waveguide. The heater height above the waveguide
is not dimensioned in the guide (OD-15a).

## Decision
1. Crossings are allowed, with these conditions:
   - the crossing segment is drawn on the thickest, highest metal available for routing (the pad
     metal level, reached through the existing via stack), not on the thin heater metal;
   - crossings are perpendicular to the bus, at most one crossing per lead, at least one ring
     radius (and never less than the routing keep-out) away from any ring coupling region;
   - every crossing is counted and listed in device metadata.
2. Calibration: the test band (ADR-0006) gets straight-throughs with N metal crossings
   (for example 0 / 10 / 20) so crossing loss is measured, not assumed. Counts are set in M06.
3. Pulley couplers reuse native GDSFactory first: `gf.components.coupler_pulley`,
   `coupler_bend`, `coupler_ring_bend` (present in 9.51.0). A shared thin helper in
   `layout/couplers.py` adapts them (edge-to-edge gap verified on polygons, curve limit from
   ADR/T-M03-E6 respected). A custom `gf.path` arc build (plan option P1) is used only if the
   native cells fail a stated requirement, recorded in the handoff.

## Consequences
Device geometry is unchanged except for the lead layer at crossings. If AIM later states a
minimum metal-to-waveguide clearance (see the AIM question list, `tasks/AIM-QUESTIONS.md`), it is
applied as a constraint.
