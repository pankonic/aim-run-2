# ADR-0007 — Shared resonator module (`layout/resonator.py`)

- Status: APPROVED (owner directive 2026-12-08)
- Authority: Owner; recorded by ADVISOR

## Owner directive (verbatim, 2026-12-08)
"in the layout/ i want a file called resonator.py tthat has a type either ring, racetrack or
custom, for now dont worryabout the custom only the ring and racetype type, and then the zhu.py
uses the resonator which is a device from GDSFactory, same for the victor_torres"

## Decision
1. `layout/resonator.py` is the single source of resonator geometry for the project.
   One public factory, e.g. `create_resonator(kind, ...)`, with `kind` one of `"ring"`,
   `"racetrack"`, `"custom"`:
   - `ring`: circular closed loop (radius, width, cross-section);
   - `racetrack`: two 180° bends joined by two straights (radius, straight length, width);
   - `custom`: reserved; raises `NotImplementedError` for now.
2. Built from native GDSFactory parts (`gf.components.ring`, `bend_circular`/`bend_euler`,
   `straight`, or `gf.path` arcs and straights extruded with the active cross-section); returns a
   `gf.Component` (`@gf.cell`). No custom geometry framework.
3. The component carries metadata needed downstream: kind, radius, straight length, width,
   centreline path length (for FSR), and the reference points where couplers attach (for both
   point and pulley coupling, edge-to-edge gaps).
4. `layout/zhu.py` (`create_zhu_device`) and `layout/victor_torres.py`
   (`create_victor_torres_device`) build every ring through `resonator.py` and take the resonator
   kind as a parameter (default `ring`, per the papers). Couplers (point, pulley), buses and heaters
   are added around it; device modules do not draw ring geometry themselves.
5. Single-ring test structures (ADR-0006) also use `resonator.py`.

## Consequences
- Racetrack variants of every family become possible without new device code; whether any are
  placed is decided in M06 (sweep plan, owner approval).
- Racetrack straights change coupling length and FSR: the MATLAB solver (ADR-0003 rule 9) covers
  rings; racetrack coupling needs its own check before racetracks are placed.
- `CLAUDE.md` §6 file list gains `layout/resonator.py` (owner's file; ADVISOR does not edit it).
