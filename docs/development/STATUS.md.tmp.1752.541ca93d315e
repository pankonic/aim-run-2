# AIM Run 2 — STATUS

Authoritative status source. Writer: ADVISOR only. Updated: 2026-12-08.

## Milestones
| ID | Scope | Status |
|---|---|---|
| M00 | Repo, environment, coordination | IN_PROGRESS: plans requested |
| M01 | PDK and frame audit | QUEUED: after M00 verified |
| M02 | Paper audit, provenance | QUEUED: after M00 verified, may overlap M01 |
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
| T-M00-E1 | ENGINEERING | APPROVED → IN_PROGRESS | Implement, handoff `handoffs/M00.md` |
| T-M00-D1 | DOCUMENTATION | IN_PROGRESS (GO 2026-12-08) | Create 8 vault items, then `DONE` |
| T-M01-E1 | ENGINEERING | QUEUED | Wait for T-M00-E1 VERIFIED |
| T-M02-E1 | ENGINEERING | QUEUED | Wait for T-M00-E1 VERIFIED |

## Decisions
ADR-0001 governance; ADR-0002 confidentiality; ADR-0003 toolchain; ADR-0004 deliverables.

## Open owner decisions
| ID | Question | ADVISOR recommendation |
|---|---|---|
| OD-7 | Email rule amendment | OPEN: owner gives date 11/30/26; email text/file still needed in `PDK/amendments/` |
| OD-8 | Are `ZHU.gds` / `VICTOR_TORRES.gds` full dies or blocks for one combined die? | OPEN: re-asked 2026-12-08 |

## Resolved owner decisions (2026-12-08)
| ID | Decision | Recorded in |
|---|---|---|
| OD-6 | Owner turned Obsidian Sync off; ADVISOR verified `core-plugins.json` `"sync": false`, `"publish": false` | ADR-0002 rule 7 |
| OD-3 | Private GitHub repo `aim-run-2` authorized after M00 verified | ADR-0002 rule 5 |
| OD-9 | `Previous Run/` may be read and checked, never imported | ADR-0002, T-M02-E1 |
| OD-10 | PDK-derived values never committed | ADR-0002 rule 8 |
