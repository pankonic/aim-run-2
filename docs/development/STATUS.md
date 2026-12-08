# AIM Run 2 — STATUS

Authoritative status source. Writer: ADVISOR only. Updated: 2026-12-08.

## Milestones
| ID | Scope | Status |
|---|---|---|
| M00 | Repo, environment, coordination | CLOSED 2026-12-08 (private remote `main` = `be3bbb0`) |
| M01 | PDK, email amendment and frame audit | IN_PROGRESS (plan approved 2026-12-08) |
| M02 | Paper + legacy audit, provenance | IN_PROGRESS (plan approved 2026-12-08), parallel with M01 |
| M03 | Primitives (cross-sections, edge coupler, heater + pads) | PROPOSED |
| M04 | `create_zhu_device` | PROPOSED |
| M05 | `create_victor_torres_device` | PROPOSED |
| M06 | Sweep plan (owner approval) | PROPOSED |
| M07 | Placement + routing: `ZHU.gds`, `VICTOR_TORRES.gds` | PROPOSED |
| M08 | Verification of both | PROPOSED |
| M09 | `AIM_RUN_2.gds` combination, release decision | PROPOSED |

No milestone advances automatically.

## Tasks
| ID | Assignee | Status | Next action |
|---|---|---|---|
| T-M00-E1 | ENGINEERING | VERIFIED 2026-12-08 | none |
| T-M00-E2 | ENGINEERING | VERIFIED 2026-12-08 | none |
| T-M00-D1 | DOCUMENTATION | VERIFIED 2026-12-08 | Refresh vault when STATUS changes |
| T-M01-E1 | ENGINEERING | IN_PROGRESS | Audit; handoff `handoffs/M01.md` |
| T-M02-E1 | ENGINEERING | IN_PROGRESS | Audit; handoff `handoffs/M02.md` |

## Decisions
ADR-0001 governance; ADR-0002 confidentiality; ADR-0003 toolchain; ADR-0004 deliverables.

## Open owner decisions
| ID | Question | ADVISOR recommendation |
|---|---|---|

| OD-12 | May ENGINEERING add `gplugins` (GDSFactory's plugin package) with a local mode solver for group index, dispersion and coupling estimates? | Yes, local solvers only, no cloud solvers; needed before M04 |

## Resolved owner decisions (2026-12-08)
| ID | Decision | Recorded in |
|---|---|---|
| OD-6 | Owner turned Obsidian Sync off; ADVISOR verified `core-plugins.json` `"sync": false`, `"publish": false` | ADR-0002 rule 7 |
| OD-7 | Email amendment supplied by owner: `PDK/amendments/` text file dated 2026-11-30; same handling as PDK | ADR-0002; input to T-M01-E1 |
| OD-8 | `ZHU.gds`, `VICTOR_TORRES.gds` full test dies; `AIM_RUN_2.gds` one die, top/bottom halves, one family each (owner confirmed) | ADR-0004 |
| OD-11 | Only `AIM_RUN_2.gds` is submitted; `ZHU.gds`, `VICTOR_TORRES.gds` are DRC-clean development dies, never exported | ADR-0004 |
| OD-3 | Private GitHub repo `aim-run-2` authorized after M00 verified | ADR-0002 rule 5 |
| OD-9 | `Previous Run/` may be read and checked, never imported | ADR-0002, T-M02-E1 |
| OD-10 | PDK-derived values never committed | ADR-0002 rule 8 |
