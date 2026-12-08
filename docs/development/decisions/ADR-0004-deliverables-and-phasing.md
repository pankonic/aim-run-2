# ADR-0004 — Deliverables and phasing

- Status: APPROVED (OD-8 and OD-11 resolved and confirmed by owner 2026-12-08)
- Date: 2026-12-08
- Authority: Owner directive, 2026-12-08

## Owner directive (summary of the owner's message of 2026-12-08)
- Three layouts: `VICTOR_TORRES.gds` (only Helgason/Torres-Company paper designs), `ZHU.gds` (only
  Zhu paper designs), `AIM_RUN_2.gds` (both).
- Heaters on each ring.
- Parameterized generator functions, e.g. `create_victor_torres_device(...)` and
  `create_zhu_device(...)`.
- Use GDSFactory automatic routing to maximize the content in the design area.
- Build `ZHU.gds` and `VICTOR_TORRES.gds` first. Combine into `AIM_RUN_2.gds` only after both are
  accepted.
- The owner wants help choosing rows, sweep counts and sweep parameters.

## Decision: phasing onto the roadmap
| Milestone | Output |
|---|---|
| M00 | Repo, environment, smoke test, coordination |
| M01 | PDK and frame audit (layers, rules, heater/pad stack, frame, DRC entry point) |
| M02 | Paper audit: parameter provenance for both papers, sweepable parameters |
| M03 | Primitives: cross-sections, edge coupler, heater + pads, bends |
| M04 | `create_zhu_device(...)` |
| M05 | `create_victor_torres_device(...)` (published reference + dual-bus variant) |
| M06 | Sweep plan per family: owner approves ranges, counts, priorities |
| M07 | Placement + routing: `ZHU.gds`, `VICTOR_TORRES.gds` |
| M08 | Verification of both (GDS readback, official DRC) |
| M09 | `AIM_RUN_2.gds` combination, verification, owner release decision |

## Note on "routing optimizer"
GDSFactory provides routing functions (bundle and single routes, some obstacle-aware); it does not
globally optimize placement. Density is maximized by a project script that searches row/column
layouts, routes each candidate with GDSFactory, rejects failures and ranks survivors
(`CLAUDE.md` §7). The exact routing APIs are verified against the installed release.

## OD-8 resolved (owner, 2026-12-08)
Owner: "do a full die for this, and for the B) yes that is the idea".
Owner confirmation (2026-12-08): "yes each a full die, these are mainly for testing, and
AIM_RUN_2.gds is 1 die, split top and botth half roughly".
Confirmed decision:
- Split of `AIM_RUN_2.gds` is top half / bottom half, one family per half. Because the coupler
  facets are the left and right edges, each family gets roughly half of each facet's coupler
  capacity. Which family sits on top is proposed in M07.
- `ZHU.gds` and `VICTOR_TORRES.gds` are each a full die (proposed 6000 x 8500 µm, subject to the
  M01 frame check), packed with that family only.
- `AIM_RUN_2.gds` is one die split between the two families, roughly half each.
- Consequence: the placement/routing script takes a device candidate list and a die region as
  inputs, so the same code packs a full die or a half die. `AIM_RUN_2.gds` is re-packed from a
  selected subset, not a copy of the two full dies.
## OD-11 resolved (owner, 2026-12-08)
Owner: "only the AIM_RUN_2.gds". Only `AIM_RUN_2.gds` is a fabrication candidate. `ZHU.gds` and
`VICTOR_TORRES.gds` are full-die development layouts: they must still pass official DRC (their
devices feed `AIM_RUN_2.gds`), but they never go through the foundry export macro and are never
submitted. M09 release gates (export, checksums, owner sign-off) apply to `AIM_RUN_2.gds` only.
