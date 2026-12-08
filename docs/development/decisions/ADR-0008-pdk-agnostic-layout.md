# ADR-0008 — `layout/` is PDK-agnostic

- Status: APPROVED (owner directive 2026-12-08)
- Authority: Owner; recorded by ADVISOR

## Owner directive (verbatim, 2026-12-08)
"okay just making sure the layout general code has nothing to do wiwth the PDK right? the layout
code shoulkd be PDK agnostic"

## Finding (ADVISOR audit of `layout/` at `ed25ed9`)
Already agnostic: no layer numbers, no PDK file access, no rule values; layers are passed in as
`LayerSpec`; cross-sections are built from parameters; tests run on fake rules.
Not yet agnostic:
1. `layout/couplers.py`, `heaters.py`, `resonator.py` import `pdk.rules.Rules`, so `layout/`
   depends on the AIM integration package.
2. Some constraint names carry AIM terms (`diam_*`, `to_diam`), and `layout/config.py` holds the
   `AIM_*` path keys (local configuration, not layout).

## Decision
1. Dependency direction: `pdk/` may import `layout/`; `layout/` never imports `pdk/` and never
   names AIM layers, files or rule IDs.
2. `layout/` defines a generic constraint interface (e.g. `layout/constraints.py`, a dataclass of
   generic names: `wg_min_width`, `dicing_overlap_min/max`, `heater_min_space`, `via_size`, ...).
   `pdk/` builds it from the local AIM rules file. Any PDK, including GDSFactory's generic PDK,
   can supply one.
3. Layers reach `layout/` only as parameters or active-PDK layer/cross-section names
   (e.g. `"WG"`, `"HEATER"`), mapped to AIM layers in `pdk/`.
4. `layout/config.py` (local path keys) moves out of `layout/` (e.g. to `pdk/` or a top-level
   `config.py`), since it is environment, not geometry.
5. A test enforces it: no `pdk` import and no AIM layer names or `AIM` strings in `layout/*.py`;
   and every public `layout/` factory builds under GDSFactory's generic PDK with a generic
   constraint set.

## Consequences
Same geometry and the same DRC results on the AIM deck; only module boundaries and names change.
M04/M05 device modules follow the same rule.

## Refinement 2026-12-08 (ADVISOR, owner question "it needs to import the rules but ... not specific information right?")
Rule values reach `layout/` through GDSFactory's native mechanism: `pdk/` stores the generic
constraint values in the active PDK's `constants` (`gf.Pdk.constants`). `layout/constraints.py`
lists the required generic key names and reads them with `gf.get_active_pdk().constants`,
raising a clear error when a key is missing. `layout/` therefore knows *which* constraints it
needs, never *which PDK* supplies them or their values. Tests activate `gf.gpdk` with fake
constants.
