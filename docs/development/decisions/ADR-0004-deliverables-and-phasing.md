# ADR-0004 — Deliverables and phasing

- Status: APPROVED (die interpretation open: OD-8)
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

## Open
OD-8: are `ZHU.gds` and `VICTOR_TORRES.gds` each full-die layouts, or blocks sized to merge into a
single `AIM_RUN_2.gds` die?
