# ADR-0010 — Design scripts folder, Zhu RC coupler default, Torres Device 2

- Status: APPROVED (owner directive 2026-12-08)
- Authority: Owner; recorded by ADVISOR

## Owner directive (verbatim, 2026-12-08)
"in this directory ill want a folder for like writing teh designs like a main.py but for each
design that produces an output .gds sfile, for that, have code for with and wwithout a pulley on
the RC ring, but with the WITH a pulley just commented out.
yes every ring gets  a heater, and i know torres uses device 1 but write both device 1 and 2, and
the heater height sure do that"

## Decision
1. `designs/` at the repository root holds one runnable script per design (e.g.
   `designs/zhu.py`, `designs/victor_torres.py`, later `designs/aim_run_2.py`). Each script
   activates the PDK, builds its design from `layout/` factories with explicit, labeled
   parameters, and writes a `.gds` to the ignored `out/` folder (e.g. `out/designs/`). Scripts
   are the application layer: they may import `aim_run2_pdk`; `layout/` stays PDK-agnostic
   (ADR-0008). No PDK-derived value appears in a script; design values (simulated, published,
   owner) are labeled in comments.
2. Zhu RC-to-pump-bus coupler: the ACTIVE default is a point coupler (straight bus). The pulley
   variant is present in the design script as commented-out code, ready to switch. This replaces
   ADR-0006 item 2 (RC pulley default). The NR-to-drop-bus coupler stays a pulley (ADR-0006).
   `create_zhu_device` keeps both options (`rc_bus_coupling="point" | "pulley"`).
3. Every ring carries a heater (confirmed).
4. Torres-Company: both Helgason Device 1 and Device 2 are implemented as variants
   (`variant="dev1" | "dev2"`), replacing ADR-0005 item 2 (Device 2 out of scope). Device 2
   keeps its own published FSR regime and is labeled as differing from the owner's ~100 GHz
   target; its radii at 750 nm come from the MATLAB solver like Device 1.
5. Heater height above the waveguide: added to the foundry question list
   (`docs/development/tasks/AIM-QUESTIONS.md`) for the owner to send to AIM; until answered the
   layout keeps the labeled assumption (OD-15a) and the ADR-0009 crossing conditions.

## Consequences
M04 and M05 scopes grow (RC default, Torres Device 2, design scripts). MATLAB phase 2 adds
Device 2 runs. Full-die scripts (`ZHU.gds`, `VICTOR_TORRES.gds`, `AIM_RUN_2.gds`) arrive with
M07; until then the scripts write device-level GDS.
