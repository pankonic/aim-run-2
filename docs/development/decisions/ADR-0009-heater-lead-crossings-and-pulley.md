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

## Addendum 2026-12-08 (ADVISOR): pulley fallback adopted
Native cells were tried first (evidence: `handoffs/M03.md` addendum, items a and b).
`coupler_pulley` fails compactness: its Bezier tails clear the ring only when the half length is
several times the ring radius, and its curvature is not controlled. `coupler_bend` and
`coupler_ring_bend` have compact tails, but the measured wrap radius did not match the request,
point density is not settable directly, and the cells add a second ring and off-grid references,
so the gap could not be verified. `layout/couplers.py::pulley_coupler` is therefore built from
native `gf.path.arc`/`euler`/`straight` with a polygon-measured gap test, chord count from
the curve limit and a clearance check. A native cell may replace it later only if it passes the
same gap test unchanged.
Owner decision 2026-12-08 (verbatim): "okay just stay wwith the custom stuff then". The custom
`pulley_coupler` and the existing taper-based `edge_coupler` are kept. `coupler_bend`,
`coupler_ring_bend`, `coupler_pulley`, `edge_coupler_silicon` and `edge_coupler_array`
are not adopted.

Owner decision 2026-12-08 (verbatim): "iof its only 1-2.5% then nthats good il just keep the vertical
heater placement for now". Zhu heater leads stay vertical (RC down, NR up); left/right leads not
adopted. Leads outside the ring are wide or on the pad-metal level; the metadata reports the
lead-to-arc squares ratio (ADVISOR estimate of the lead loss: about 1 to 2.5 % for the extra lead
length, unsimulated).

## Amendment 2026-12-08 (ADVISOR): crossing criterion
The condition "at least one ring radius from any coupling region" is replaced by a measured one: at
every crossing, the edge-to-edge distance between the crossed bus and every ring at that position
(measured on polygons) must be at least the crossing keep-out argument. Device metadata reports the
minimum separation per crossing and a `crossing_clear_of_rings` flag, which must be true in every
design cell. Lead widening or an early switch to pad metal outside the ring is deferred (lead-to-arc
squares ratio recorded meanwhile).
