# ADR-0011: Torres-Company aux ring position derived from the gaps; straight horizontal buses

- Status: APPROVED (owner directives 2026-12-08; geometry worked out by ADVISOR)
- Authority: Owner

## Owner directives (verbatim, 2026-12-08, in order)
1. "yes remove the sides and put an angle instead of sides for the aux ring, like i want the aaux
   ring to be placed at an angle wwith repect to the +x of the main cavity"
2. "do both the thea and gap, but both waveguides for the vicror torres should be straight, no
   pulleys for this."
3. "for the victor torres like if i put an aangle of -30 degrees the aux wowuld be at -30 degrees
   like diagonally down and to the right of the mmaain cavity, and both waaveguides are still
   straaight and horizontal"
4. After ADVISOR showed that one horizontal common bus fixes the angle: "okay then maybe dont
   have the angle as an input but id like it at some angle to minimize the amount of vertical
   space used on the die so maybe given the gap between the aux rinfg and its bus waveguidfe,
   calculaate the smallest angle wwher eit can be placed cuz i dont want the two rings directly
   vertical from each other."

Directive 4 supersedes 1 to 3 where they conflict. The tilted-bus design drafted after directive 2
is withdrawn.

## Decision
- No `aux_side` and no angle input. The aux ring sits below the main ring centre, between the
  main ring and the common bus (paper topology, H Fig. 1c), on the +x side.
- The inputs are the ring-ring, main-bus and aux-bus gaps (edge-to-edge). The aux centre follows in
  closed form: its height above the bus is set by the aux-bus gap, and its distance to the main
  centre by the ring-ring gap. The angle from the main ring's +x axis is therefore
  theta = asin(dy / d) with the +x solution (|theta| < 90 degrees). This is the smallest-magnitude
  angle, so the two rings are never vertically stacked. The angle is reported in metadata.
- With this placement the aux ring lies inside the main ring's vertical extent above the bus, so it
  adds no die height. The device height is set by the main ring, the bus and the heater pads.
- The common bus (bus i) and the optional second bus (option A, above the main ring) are straight
  and horizontal. No pulleys and no tilted bus in the Torres-Company devices.
- Validation raises an error if no placement exists (for example if the ring-ring distance is
  shorter than the required height difference) or if the aux ring, its heater or its leads violate
  a clearance.

## Consequences
- This matches the original M05 plan geometry (closed form dx = sqrt(d^2 - dy^2)), minus the side
  option. It supersedes the M05 D3 approval and the tilted-bus draft.
- For the 750 nm radii and the published gaps, the angle comes out at about -54 degrees (ADVISOR
  estimate, to be confirmed by the polygon test).

## Amendment 2026-12-08 (owner)
"okay so thre should be a bus waveguide for each ring for the victor torres". The owner chose that
the bottom bus still couples both rings, as in the paper. The two-bus layout is therefore the
standard Torres design for Device 1 and Device 2: the bottom common bus couples the main and aux
rings, and the top straight horizontal bus couples the main ring only. The single-bus paper
reference stays buildable and is kept as a labeled reference variant.
