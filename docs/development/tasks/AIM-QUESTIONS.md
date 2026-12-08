# Questions for AIM Photonics (owner sends; ADVISOR keeps the list)

- Status: CLOSED, NOT SENT. Owner 2026-12-08: "completely ignore the aim questions and github support purge tasksk". The labeled assumptions (heater height) and the informational curve check stay permanent; ADR-0009 crossing conditions stay. Drafted by ADVISOR 2026-12-08. Contains no PDK values; refers to the guide by
  section name only. Owner sends by email and records the reply date here.

## Q1 — Drawing Curves, Rule 1 (OD-27)
The Thick SiN PIC Design Guide v2.0 ("Drawing Curves", Rule 1) limits the edge-segment length of
curved features. On the manufacturing grid, large-radius arcs necessarily contain longer
near-axis edges after snapping, and collinear segments merge. Is this rule checked by the golden
DRC deck? If so, how is it measured (on snapped edges, after merging collinear vertices, or only
on non-axis edges), and is drawing the arc with pre-snap chords at the limit acceptable?

## Q2 — Heater and metal height above the SiN waveguide (OD-15a, ADR-0009/0010)
The process cross-section in the guide does not dimension the vertical distance between the
ZNAM waveguide and the heater metal (HMAM), nor between the waveguide and the pad metal (HLAM).
Please provide (a) the nominal oxide thickness between ZNAM top and HMAM, (b) between ZNAM top
and HLAM, and (c) any minimum lateral or vertical clearance recommended when metal lines cross
over a waveguide (we plan perpendicular crossings on the pad-metal level).

## Replies
| Q | Date received | Answer summary (local reference if confidential) |
|---|---|---|
| Q1 | | |
| Q2 | | |
