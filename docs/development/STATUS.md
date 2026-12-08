# AIM Run 2 — STATUS

Authoritative status source. Writer: ADVISOR only. Updated: 2026-12-08.

## Milestones
| ID | Scope | Status |
|---|---|---|
| M00 | Repo, environment, coordination | CLOSED 2026-12-08 (private remote `main` = `be3bbb0`) |
| M01 | PDK, email amendment and frame audit | CLOSED 2026-12-08 (die fits frame; amendment in guide + deck; DRC runs headless; OD-13..16 raised) |
| M02 | Paper + legacy audit, provenance | CLOSED 2026-12-08 (provenance matrix, radius estimate ~227 µm @ n_g 2.10; OD-18, OD-19 raised) |
| M03 | Primitives (layer loader, cross-sections, edge coupler, heater + pads, local solver) | IN_PROGRESS (plan approved 2026-12-08; pushes frozen, INC-0001) |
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
| T-M01-E1 | ENGINEERING | VERIFIED 2026-12-08 | none |
| T-DOC-02 | DOCUMENTATION | VERIFIED 2026-12-08 | Keep canvas and file tree current with STATUS |
| T-M02-E1 | ENGINEERING | VERIFIED 2026-12-08 | none |
| T-M03-E1 | ENGINEERING | APPROVED → IN_PROGRESS (local only) | Leak-guard extension first, then primitives |
| INC-0001 | ADVISOR | OPEN | PDK values in pushed history (`c560acc`); pushes frozen; owner decision OD-20 |

## Decisions
ADR-0001 governance; ADR-0002 confidentiality; ADR-0003 toolchain; ADR-0004 deliverables;
ADR-0005 device selection, buses, facet edges.

## Open owner decisions
| ID | Question | ADVISOR recommendation |
|---|---|---|

| OD-15b | Foundry export procedure: no procedure in the PDK documents; supplied macro needs SiEPIC-Tools and appears broken | Owner asks AIM before M09 |
| OD-20 | INC-0001 remediation: A = rewrite history and force-push to remove two PDK values; B = accept and document | A (cheap now, owner-only repo; owner earlier said PDK values must never be committed) |
| OD-17 | PDK documents carry DoD Distribution Statement F ("further dissemination only as directed by AFRL/RYDI"). Does the owner's authorization to process them with Claude (Anthropic) satisfy that restriction? | Owner confirms with AIM or the institution's export-control office; see ADR-0002 |

## Resolved owner decisions (2026-12-08)
| ID | Decision | Recorded in |
|---|---|---|
| OD-6 | Owner turned Obsidian Sync off; ADVISOR verified `core-plugins.json` `"sync": false`, `"publish": false` | ADR-0002 rule 7 |
| OD-7 | Email amendment supplied by owner: `PDK/amendments/` text file dated 2026-11-30; same handling as PDK | ADR-0002; input to T-M01-E1 |
| OD-8 | `ZHU.gds`, `VICTOR_TORRES.gds` full test dies; `AIM_RUN_2.gds` one die, top/bottom halves, one family each (owner confirmed) | ADR-0004 |
| OD-11 | Only `AIM_RUN_2.gds` is submitted; `ZHU.gds`, `VICTOR_TORRES.gds` are DRC-clean development dies, never exported | ADR-0004 |
| OD-16 | Facets on left and right die edges only | ADR-0005 |
| OD-18 | Torres dual-bus option A "for now": bus ii on the far side of the main ring | ADR-0005 |
| OD-19 | Zhu Device 2 and Device 3; Torres Device 1 (follows ~100 GHz target) | ADR-0005 |
| OD-13 | Owner accepted ADVISOR recommendation: baselines at or above the `GF919cr` recommended space; sweep points below it allowed down to the hard minimum, labeled, with a waiver request if the foundry requires one | T-M01-E1; M06 |
| OD-14 | Heater pads sized for individual DC needle probes (owner: "probably"); exact pad size/pitch labeled "assumed" until confirmed | M03 |
| OD-15a | ZNAM-to-heater distance: guide stack schematic (local G p4-6) dimensions the top cladding and metal thicknesses but not the heater height; design uses a labeled assumption; affects only heater-efficiency estimates | M03 |
| OD-15c | Golden DRC deck: owner says assume AIM runs it before fabrication; the KLayout deck is an initial check only (DRC user guide p1) | M08/M09 |
| OD-12 | `gplugins` permitted, local solvers only; added in M03 after compatibility check | ADR-0003 rule 8 |
| OD-3 | Private GitHub repo `aim-run-2` authorized after M00 verified | ADR-0002 rule 5 |
| OD-9 | `Previous Run/` may be read and checked, never imported | ADR-0002, T-M02-E1 |
| OD-10 | PDK-derived values never committed | ADR-0002 rule 8 |
