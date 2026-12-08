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

## Amendment 2026-12-08 (owner, verbatim)
"why did you put the VARIANTS in that file shouldnt those not be in there only in the designs
stuff like it currently is"

Decision: `layout/` factories carry no device-variant tables and no published or simulated
parameter values. Widths, radii and gaps are required arguments. Device names, published values
with provenance, and simulated values live only in `designs/` (and the registry draws from
there). An optional free-text name or tag may be stored in metadata, but it never selects
geometry. This supersedes the "variant key" part of the M04 D2 / M05 D1 signature approvals.

## Amendment 2 2026-12-08 (owner, verbatim)
"cant you just have the designs .py files have the device dictionarys of valaues, and just call
the functions like create in the layout/victory torres and all that, like haave no speciifc
values in the layout stuff, and call functions with speciifc calues in the designs/"

Decision: `layout/` contains no design or assumed numeric values: no numeric defaults on
public functions and no design constants. Rule values come only from the active PDK through
`constraints.py`. Pure implementation constants (point counts, an end-point offset) are
allowed on a reviewed allow-list, enforced by a guard test. `designs/*.py` hold one labeled
parameter dict per device plus shared settings dicts and call the `layout/` factories. The
PDK cell registry draws its values from `designs/` (`designs` becomes a package).

## Amendment 3 2026-12-08 (owner, verbatim; partly reverses amendment 2)
"so whaat values in the layout/ should there be? if it needs like default stuff then do device 1
from the zhu and victor torres the shape remains the same the gpas and geometrical paaraameters
just chaange" and "sorry for zhu do dev2 from the paper"

Decision: `layout/defaults.py` is the single place in `layout/` with design values: the
reference sets TORRES_DEV1 (Helgason Device 1) and ZHU_DEV2 (Zhu Device 2) from the papers, plus
labeled shared assumed settings. Where a paper gives no value, the default is a labeled simulated
value or a placeholder, never an invented published value. Public factories default to these, so
each builds with no arguments as the reference device. `designs/` overrides per device (for
example the 750 nm simulated radii and the Dev 3 widths). Internal cached cells keep no defaults.
The guard test allows numeric literals in `layout/` only in `defaults.py` and on the
implementation allow-list.
Refinement (owner, verbatim): "in the designs even though there are defaaults can out stil put the
code for those so i can see whaat all is made." The `designs/` dicts list every factory argument
explicitly with value and label, even when equal to the default. A test checks that each call
passes the full parameter set.

## Amendment 4 2026-12-08 (owner, verbatim): "do the papers orientation"
The Zhu device follows the orientation of Zhu Fig. 1c (p2) and Fig. 2a (p3): the pump bus (bus i) is
on top, with the RC upper-right coupled to it; the NR is lower-left, coupled to the RC and through the
pulley to the bottom drop bus (bus ii). The pump enters on the left, and the drop leaves on the bottom
bus at the right. The heater leads still leave each ring on the side away from its own bus. The
earlier layout (the same topology rotated by 180 degrees) is replaced.

## Amendment 5 2026-12-08 (owner, verbatim)
"i dont want any comments in the code referring to aany stops or anyting in the obsidian or mile
stones or anything, as well as things like "one haeteer per ring" text in the designs, thats just
assumed"

Decision: Python code (all tracked .py files) contains no references to project process: ADRs,
milestones, task IDs, open decisions, plans, handoffs, status, the vault, owner or advisor
directives, or run IDs. It also contains no comments that state the obvious. Allowed: technical
"why" comments, paper citations for values, and the short value-type labels the leak guard depends
on (published / simulated / assumed value / owner value / test value / placeholder). A guard test
enforces this. The owner hand-edits `designs/`, so workers merge into the current files and never
overwrite them.

## Amendment 6 2026-12-08 (owner): Zhu RC coupler is a pulley
Asked with the 750 nm results (the straight point coupler at AIM's recommended spacing reaches the
published RC coupling only partly for Dev 2 and far short for Dev 3), the owner chose "Pulley for
both". The Zhu RC-to-pump-bus coupler is therefore the pulley for Device 2 and Device 3; in
`designs/zhu.py` the point version remains below it, commented out. This replaces item 2 of this
ADR (point coupler default). The NR drop coupler remains a pulley. Each pulley gap is chosen at or
above the recommended spacing, large enough that the wrap needed for the target coupling is long
compared with the transition bends.
