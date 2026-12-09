# `layout/`: what each file does and why it is built that way

- Author: ADVISOR, 2026-12-08. Describes the code as of `origin/main` after the pulley helper push.
- Contains no foundry values. Rule values live only in the ignored local configuration and reach the code through the active PDK.

## The ground rules every file follows

1. **Native GDSFactory first.** The order of preference is: an upstream cell as is, then a thin
   wrapper around upstream parts, then custom geometry, recorded with the reason (CLAUDE.md
   section 6, ADR-0003). "Custom" here never means a new framework. Every custom cell is still a
   `@gf.cell` that returns a `gf.Component` with native ports, built from native parts
   (`gf.path.arc`, `gf.path.euler`, `gf.components.taper`, `gf.components.ring`, ...).
2. **PDK-agnostic (ADR-0008).** `layout/` never imports `aim_run2_pdk`. Layers are passed in by
   generic name (WG, HEATER, VIA, PAD, PAD_OPEN, LABEL). Rule values (minimum width, minimum
   space, curve edge limit, via enclosure ...) are read from the *active* PDK through
   `layout/constraints.py`. The same code runs under the AIM PDK or under GDSFactory's generic
   `gpdk` with test values, and a guard test enforces this.
3. **Verified geometry, not assumed geometry.** Gaps are edge-to-edge and are measured on the
   drawn polygons after grid snapping. Curves are drawn so that no segment exceeds the guide's
   curve limit. Every cell is checked against the official AIM DRC deck in the tests.
4. **Values are labeled.** Defaults in the code are either published (with paper and page),
   owner targets, or clearly marked *assumed* / *test value*. Nothing pretends to be a foundry or
   simulated value.

Why the native cells often do not fit as is: most upstream GDSFactory cells were written for
small silicon devices on the generic PDK. They have fixed point counts, their own built-in
geometry (rings, buses, couplers) and their own layer names, and they do not check gaps. Your
rings are a few hundred micrometres across in thick SiN, with AIM's curve rule and your own
labeling, bus and heater conventions. Where a native cell met those needs it is used directly.
Where it did not, the reason is given below.

---

## `constraints.py`: where rule values come from

**What it does.** It defines `LayoutConstraints`, a typed set of rule fields (NaN by default,
unknown fields rejected), plus `get_constraints()` / `get_assumptions()`, which read them from
`gf.get_active_pdk().constants`. `effective_curve_edge()` gives the chord length used for all
curved drawing.

**Why custom.** GDSFactory has no standard place for foundry design rules, only a free
`constants` slot on the PDK (a kfactory `Constants` object). This file types that slot, so that a
missing or misspelled rule fails loudly instead of silently becoming a default. It is the only
door between the layout code and the AIM rules, which is what keeps `layout/` PDK-agnostic
and keeps rule values out of Git.

## `resonator.py`: `create_resonator(kind, radius, width, straight_length, ...)`

**What it does.** It is the single source of ring geometry (ADR-0007): every ring in every
device is built here. `kind="ring"` gives a closed ring; `kind="racetrack"` gives two half rings
joined by two straights and merged into one polygon with one hole (no seams). `"custom"` is
reserved and raises an error for now. Metadata records the centreline length and the anchor
points where couplers attach.

**Native parts used.** `gf.components.ring` (full and half), `gf.components.rectangle`, and the
KLayout `Region.merged()` call.

**Why a wrapper and not the native cell directly.**
- `gf.components.ring` defaults to an *angle* resolution. On a large ring that produces segments
  longer than the AIM curve limit, so the wrapper passes `distance_resolution` from the curve
  limit instead.
- GDSFactory has no plain racetrack ring cell (only spiral racetracks and full ring-with-bus
  assemblies), so the racetrack is assembled from native half rings and merged into one polygon.
- One entry point means both papers' devices and the test structures cannot drift apart in how
  a ring is drawn, validated or described.

## `couplers.py`: `edge_coupler(...)` and `pulley_coupler(...)`

### `edge_coupler`: inverse taper at the facet
**What it does.** It draws a linear inverse taper from the owner tip width to the bus width.
The tip extends into the dicing band (`facet_overlap`), followed by an access straight. It
places the label text (`1Ai`, `T1Aii`, ...) beside each physical coupler and checks the tip,
length and band position against the active rules.

**Native parts used.** `gf.components.taper`, `gf.components.straight`.

**Why not `edge_coupler_silicon` / `edge_coupler_array`.** `edge_coupler_silicon` is just
`gf.components.taper` under another name, so the drawn shape is identical. The wrapper exists for
what upstream does not do: dicing-band placement, your labeling scheme and the rule checks.
`edge_coupler_array` places N copies at a fixed pitch with its own text style, but facet
positions here come from each device's ports and later from the die placer (M07). Owner decision
2026-12-08: keep the existing coupler (ADR-0009).

### `pulley_coupler`: bus wrapped around a ring
**What it does.** It builds the bus: a straight lead-in, an Euler transition, a concentric arc at
an exact edge-to-edge gap from the ring, then a mirror-image Euler transition and straight. The
chord count follows the curve limit. After building, it measures the real gap on the polygons and
raises an error if the bus enters the ring's clearance zone. Ports are `o1` and `o2`.

**Native parts used.** `gf.path.straight`, `gf.path.euler`, `gf.path.arc`, extruded with the bus
cross-section.

**Why not the native pulley cells (ADR-0009 addendum).**
- `coupler_pulley`: its Bezier S-tails only clear the ring when the coupler is several times the
  ring radius long (measured), which is impractical on a die. Their bend radius is also not
  controlled, it draws its own ring, and its point count is fixed.
- `coupler_bend` / `coupler_ring_bend`: the tails are compact, but the measured wrap radius
  did not match the request. The cells also add a second ring and off-grid pieces, so the coupling
  gap, the most performance-critical number, could not be verified.
- Owner decision 2026-12-08: keep the custom pulley. A native cell may replace it later only if
  it passes the same polygon gap test unchanged.

## `heaters.py`: `ring_heater(layers, radius, ring_width, lead_direction, ...)`

**What it does.** It draws a two-terminal heater over one ring: a heater-metal arc that follows
the ring, open on the lead side. Two straight leads run up or down (with a 45 degree fan-out when
the opening is narrower than the pad pitch) to contact patches with via arrays, pad metal and pad
openings. Ports `e1` and `e2` sit on the pads. Pad size, pitch, heater width and margins are
labeled *assumed* until the foundry/probe questions are answered (OD-14, AIM-QUESTIONS Q2).

**Native parts used.** `gf.path.arc` (extruded with a heater cross-section) for the arc, and
native rectangles and ports for leads, vias and pads.

**Why not `ring_single_heater` / `ring_double_heater` / `via_stack`.**
- `ring_single_heater` and `ring_double_heater` are complete *ring + bus + heater* assemblies
  with a fixed coupler topology. Your devices need two rings with different couplers
  (point/pulley), two buses, and one independent heater per ring. Using them would mean
  discarding most of the cell.
- Their heater geometry and leads follow the generic PDK's metal stack and layer names. Here the
  leads must leave only up or down (facets are left/right only), must not short the two heater
  nets, and must respect the AIM via size, pitch and enclosure.
- `via_stack` assumes the generic multi-metal stack and its via cells. The heater needs a via
  array sized and spaced from the AIM rules on the AIM heater/pad levels, with the enclosure
  checked in the cell, so the array is drawn directly.

## Shared modules and the thin device composers

`zhu.py` and `victor_torres.py` have the same skeleton, in the same order: validate the inputs, place the rings
(`create_resonator`), place the buses (and pulleys), place the heaters and their leads, attach the facet couplers and labels,
run the post-build checks (gaps measured on the polygons, clearances, heaters, crossings), write the metadata. Each public factory
is a `@gf.cell` with defaults from `defaults.py` and draws into the component through a plain private function. The numbers of a
device live in `defaults.py` (reference defaults) and in `designs/` (every argument written out with a label); `layout/` holds
no other values. Both factories group their settings in the frozen dataclasses of `settings.py` and use the same port pattern
(`o_L_i`, `o_R_i`, `o_L_ii`, `o_R_ii`, `e_<ring>_1`, `e_<ring>_2`) and metadata keys (`name`, `placeholders`, `topology`, `crossings`,
`lead_crossings`, `heater_offset_um`, `heater_gap_um`, `facet_port_y`, gaps, radii, widths, `centres`).

- `layers.py`: the generic level names (WG, HEATER, VIA, PAD, PAD_OPEN, LABEL), spelled once, and `levels()` which resolves them to
  layer pairs of the active PDK. Neither factory takes a `layers` argument.
- `settings.py`: `BusSettings`, `HeaterSettings`, `CouplerSettings`, `CrossingSettings`; a `None` pad, heater or facet value means the
  active PDK's assumption (`resolve_heater`, `resolve_coupler`).
- `measure.py`: grid snapping, `rect`, `box`, `layer_region`, `region_distance` (polygon to polygon, shapely), `check_gap` (raises
  when a measured gap differs from the request by more than the allowed steps) and `check_clear`.
- `heaters.py` (additions): `heater_offsets` computes the least inward offsets so that two heaters over touching rings keep the
  heater-metal minimum space of the active constraints; `heater_distance` measures it on the polygons.
- `leads.py`: the one implementation of a heater whose leads cross a bus (ADR-0009). Pad-metal bridge through via stacks at the
  pad-metal level, heater metal cut at the bus, perpendicular, one crossing per lead. With `fan_out` a crossing column closer
  than the crossing keep-out to a ring (edge to edge, measured on the polygons at that x) is moved away from it; every crossing records `crossing_clear_of_rings` and `min_ring_separation` (None where no ring lies at that x).
  Without `fan_out` the device raises. Where the sideways run leaves the arc, heater metal fills the narrow notch between run
  and arc, and the first bridge patch sits on the run, so no notch is narrower than the heater-metal space.
- `assembly.py`: input checks, `straight_bus`, `attach_facets`, `place_heaters`, `check_heaters`, `write_common_info`.

Zhu geometry (owner orientation, Z Fig. 1c, 2a): RC upper right under the top bus i, NR lower left on the bottom bus ii (pulley on the
NR's bottom); the RC height comes from `rc_bus_ii_clearance` and the RC-NR gap by the closed form shared with the Torres aux ring
(`assembly.contact_offset`); the RC heater is checked against bus ii. Heater leads are vertical (RC down, NR up). Both devices record
`lead_to_arc_squares_ratio` per ring (estimate, sheet resistance cancels).

Differences from the earlier two versions: one lead geometry for both devices (Zhu leads and Torres leads differed), explicit
heater offsets are used as given (they no longer raise), a lead that cannot be kept clear of the coupling region raises in both
devices, the Torres default is two buses (bus ii couples the main ring; `second_bus=False` is the paper reference), and the Zhu
factory no longer takes `resonator_kind`, `slot_pitch` or constraint overrides.

## Planned files (not written yet)

| File | Milestone | Will do | Native reuse planned |
|---|---|---|---|
| `sweeps.py` | M06 | parameter sets for gap-first sweeps | plain Python |
| `routing.py`, `die.py` | M07 | placement on the die, facet slots, auto-routing | native `route_bundle` / `route_single` and native die/frame handling where they fit |
| `viewer.py` | M03/M07 | open KLayout with the official layer properties | native `gf` show / KLayout |

The runnable scripts that call these and write `.gds` files live in `designs/` (ADR-0010), not in
`layout/`.

## Row routing (`routing.py`)
- `routing.py`: the planner for a row of two-bus devices. All routes to the left facet leave through the channel above the devices, all routes to the right
  facet through the channel below, so two opposite nested families never share a channel (they would cross). The device nearest a facet connects with
  S-bends; the others pass through the gaps between devices and follow nested lanes. Waypoints are drawn with native `route_single`; the right facet is planned
  in the mirror image with the same function. Every number is an argument (`RouteSettings`); the values live in `designs/rows.py`.
- Why custom: `route_bundle` handles ports that face the same way at one position along the row; with ports spread along the row it produced overlapping
  routes (checked on four devices). `route_single` with waypoints is the native call that takes an exact path.

## Die revision 3: frame, printed labels, anchored windows, geometry stacking
- **Frame (`aim_run2_pdk/frame.py`).** The chip frame (the dicing-channel level) is part of every die GDS: it is read from the foundry frame file in the local PDK
  folder at run time and added to the die component, never stored in Git. The official deck had been run on a temporary file that received the frame, so the
  deck always saw a frame even though the die file held none; the deck rules check existing frame shapes and do not require their presence. `check_frame` is the
  supplemental local check: frame present and equal to the foundry file, every waveguide tip reaches into the frame by the allowed amount, nothing else comes
  closer than the heater-level distance, content stays inside the usable area plus the tip reach.
- **Printed labels.** `edge_coupler` draws the label as polygon text (pixel font, five pixels high) on the waveguide level beside the taper, inside the die and clear of
  the frame, in addition to the GDS text label the manifest check reads. The design guide names no text level; the waveguide level is the only one that needs no
  extra process step and carries no heater or pad rule.
- **Anchored slot windows.** On the slot grid the lowest slot of a facet is the highest grid line at least two bend radii below the nearest device's port, so the
  slots above it lie above the lane stack. A route whose slot is above its lane makes the lane the slot (an L route with two bends); the others stay nested U routes
  with four bends. The 127 um slot pitch makes the lane stack and the slot window incompatible for the far devices: lanes at the slot pitch would need a channel as tall
  as the window on both sides of every row.
- **Stacking by geometry (`designs/die.py`).** Blocks move up in whole slot pitches to the lowest position where their waveguides and pads keep the block clearance
  and the probe distance to everything already placed, so one block can sit beside the slot window of the one below. Unused slot positions are counted per facet.
