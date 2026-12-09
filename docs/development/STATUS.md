# AIM Run 2 — STATUS

Authoritative status source. Writer: ADVISOR only. Updated: 2026-12-08.

## Milestones
| ID | Scope | Status |
|---|---|---|
| M00 | Repo, environment, coordination | CLOSED 2026-12-08 (closing commit `e5b4f68` after the INC-0001 rewrite; was `be3bbb0`) |
| M01 | PDK, email amendment and frame audit | CLOSED 2026-12-08 (die fits frame; amendment in guide + deck; DRC runs headless; OD-13..16 raised) |
| M02 | Paper + legacy audit, provenance | CLOSED 2026-12-08 (provenance matrix, radius estimate ~227 µm @ n_g 2.10; OD-18, OD-19 raised) |
| M03 | Primitives (layer loader, cross-sections, edge coupler, heater + pads, resonator, PDK package, local solver) | CLOSED 2026-12-08 (ADVISOR): primitives, PDK package, curve rule, packaging, pulley, close-out rework pushed `f505c5f`+`108a4eb`; 371 tests, real deck clean (hard rules), M03 hashes unchanged, heater nets verified, previews rendered; GF+ zero failures (owner check). Deferred: lead widening / early pad-metal switch. CI: not configured (not run) |
| M04 | `create_zhu_device` | CLOSED 2026-12-08 (ADVISOR): paper orientation, RC and NR pulleys (owner "Pulley for both"), coupling-matched values, run-time sweep floor; pushed `108a4eb`, `65840f9`; 389 tests, real deck clean on all cells. Open: pulley transitions not modelled |
| M05 | `create_victor_torres_device` | CLOSED 2026-12-08 (ADVISOR): two-bus standard + paper reference, coupling-matched gaps at published radii; pushed `108a4eb`, `65840f9`; real deck clean |
| M06 | Sweep and calibration plan | FIRST PASS DONE 2026-12-08 (`65840f9`, plans/M06.md, ADR-0012); owner second-pass review pending |
| M07 | Placement + routing: `ZHU.gds`, `VICTOR_TORRES.gds` | REVISION 3 PUSHED 2026-12-08 (`e70e41e`, T-M07-E2): V1 is `AIM_RUN_2.gds` (17 devices, 50 slots per side); owner second pass pending |
| M08 | Verification of both | REFRESHED 2026-12-08 (ADVISOR verified, `3c17539`): T-M08-E1 report for the three revision-3 dies (hashes, deck zero markers, frame check, printed labels, bends); T-M08-E2 SAX refreshed (predicted); T-M08-E3 V1 slides in out/report (not committed, programmatic QA). First pass pushed `4bf5a7b`, `09dc0b7`, `71afa38`. Limits: deck has no readable revision number; CI not configured (not run); Torres shift model factor about 2.5 unexplained. Owner second pass pending |
| M09 | `AIM_RUN_2.gds` combination, release decision | PREP ONLY (plans/M09.md); no export, no release; owner sign-off required |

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
| T-M03-E1 | ENGINEERING | IN_PROGRESS | A done; B1 pushed; B2 heater + C DRC runner pushed `ed25ed9` (ADVISOR re-scan clean); B3 = T-M03-E3; D replaced by T-M03-E2 phase 2 |
| INC-0001 | ADVISOR | CLOSED 2026-12-08 (owner declined the GitHub purge: "completely ignore the aim questions and github support purge tasksk") | Residual risk accepted by owner: old commits may stay reachable on GitHub by hash in the private repo |
| T-INC-0001-E1 | ENGINEERING | VERIFIED 2026-12-08 | Remote clean; local old objects pruned; bundle deleted; identity guard in `tests/test_repo_guard.py` |
| Pushes | — | UNFROZEN 2026-12-08 | Every push: full pytest (leak + identity guards), no AI attribution, self-review of plan/handoff diffs |
| T-M03-E6 | ENGINEERING | DONE, GO PUSH `6f7a81d`+`0028a30` (ADVISOR scan clean) | Curve limit PDK-wide incl. routed bends; supplemental local curve deck (informational) |
| T-M03-E7 | ENGINEERING | DONE, GO PUSH `8ffdf8f` (ADVISOR review clean) | Hatchling (local only), `aim_run2_pdk`, Python 3.12.16, `[tool.gdsfactoryplus.pdk]`, GF+ managed entries (ADR-0003 rule 13); 142 tests, hashes identical, 0 package versions changed; GF+ checks all PASS after owner rename to `aim-run2-pdk` (ADR-0003 rule 14; GO PUSH `c605dfe`) |
| T-M07-E3 | ENGINEERING | DONE 2026-12-09, pushed 9ef2179 (ADVISOR verified origin/main; full suite 467 passed) | Alternate die `AIM_RUN_2_V1_ROUTED.gds`: 26 um facet pitch (owner; `ROUTED_SLOT_PITCH` in designs/aim_run_2.py), at most two bends per route, nearest device straight, 22 devices (V1 plus the one-bus Torres reference row, ADVISOR, owner to confirm), deck 0 markers, screenshot in the owner's folder; `AIM_RUN_2.gds` unchanged |
| T-REL-03 | ENGINEERING | DONE 2026-12-09, pushed `1e5a0bc` (ADVISOR verified: 55 out/ files, no local paths, no PDK originals, guards 61 passed; full suite 462 passed, 1 guard failure from a stale import fixed before the commit) | Track and push `out/` to main: relative path in deck report headers, narrow guard change for `out/` only, no personal paths, no PDK files |
| T-M07-E2 | ENGINEERING | DONE, GO PUSH `f5fc89b`+`e70e41e` 2026-12-08 (ADVISOR verified) | Frame (DIAM) in every die with a supplemental check, printed labels, run-time lane pitch, grouped rows, straight test lines; 458 tests (both file orders); deck 106 categories zero markers on all three dies; bends at most four (accepted); no reference row (does not fit, owner option) |
| T-M07-E1 | ENGINEERING | APPROVED (ADR-0012), after M03-M05 push | Dies ZHU, VICTOR_TORRES, AIM_RUN_2 V1 Balanced + V2 100 GHz focus; T-M08-E1 verification; no export |
| T-M07-E0 | ENGINEERING | APPROVED, after the M04/M05 batch | Torres row capacity study: row 1 Dev 1, row 2 Dev 2, paper parameters, ring-ring gap swept incl. 450 nm |
| T-M06-E1 | ENGINEERING | APPROVED to plan after ADVISOR reviews the coupling table | Sweep and calibration plan; owner approves ranges, priorities, allocation |
| T-REL-02 | ENGINEERING | CANCELLED 2026-12-08 (owner: "cancel the zip") | Code-only `git archive` for external review; ADVISOR scan + owner AIM-agreement check first |
| T-DES-01 | ENGINEERING | IN_PROGRESS (uncommitted `designs/zhu.py`, `designs/victor_torres.py`; owner created `designs/`); devices also registered in `aim_run2_pdk/cells.py` for GF+ viewing | `designs/` scripts per design writing GDS (ADR-0010); after T-M03-E7 and with M04/M05 |
| T-M03-E8 | ENGINEERING | DONE, GO PUSH `d21469e`+`f5cf500` | Shared `pulley_coupler` (path-based fallback, ADR-0009 addendum); 158 tests; real deck 0 markers |
| T-M04-E1 | ENGINEERING | IN_PROGRESS (uncommitted, helper running); VARIANTS move to `designs/` (ADR-0010 amendment); same heater-space and crossing rules as M05 | `create_zhu_device`; RC point default, NR pulley |
| T-M05-E1 | ENGINEERING | IN_PROGRESS (uncommitted): Torres dev1/dev2 helper done; fixes required: heater-to-heater HMAM space (GF832c) via inward heater offset, lead fan-out so crossings clear coupling points; facet-grid S-bends deferred to M07 (deviation); VARIANTS/PUBLISHED move to `designs/` (ADR-0010 amendment) | `create_victor_torres_device`; reference + option A |
| T-M03-E5 | ENGINEERING | DONE, GO PUSH `ab0ee47` (ADVISOR scan clean) | `pdk/` gpdk-style (get_pdk, layer_map, cross_section, tech, cells, drc); geometry unchanged |
| T-M03-E4 | ENGINEERING | DONE, pushed `b193c42` (+ `78c3098` follow-up); ADVISOR scan clean | `layout/` PDK-agnostic: typed `LayoutConstraints(Constants)` from active PDK, no `pdk` import (ADR-0008) |
| T-M03-E3 | ENGINEERING | DONE, pushed `4bb1b5b` (ADVISOR scan clean; milestone review pending) | `layout/resonator.py` ring + racetrack; moves to generic constraints in T-M03-E4 |
| T-TOOL-01 | ENGINEERING | VERIFIED 2026-12-08 | SiEPIC-Tools 0.5.31; batch import OK; M01 DRC smoke unchanged; import makes one version-check GET to api.github.com (no design data, ADVISOR read source) |
| T-M03-E2 | ENGINEERING | Audit VERIFIED; phase 2 IN_PROGRESS | `69c6055`: D_int at 750 nm and radii for FSR targets, 6 rings within 0.02 %. Torres Dev 2 (ADR-0010): radii 452.749 / 46.304 um, confirm runs pending. Next: coupling vs gap at the new radii; ring-ring 735 MHz definition check |

## Decisions
ADR-0001 governance; ADR-0002 confidentiality; ADR-0003 toolchain; ADR-0004 deliverables;
ADR-0005 device selection, buses, facet edges; ADR-0006 test-structure band, Zhu NR pulley,
labeling.

## Open owner decisions
| ID | Question | ADVISOR recommendation |
|---|---|---|


## Resolved owner decisions (2026-12-08)
| ID | Decision | Recorded in |
|---|---|---|
| OD-6 | Owner turned Obsidian Sync off; ADVISOR verified `core-plugins.json` `"sync": false`, `"publish": false` | ADR-0002 rule 7 |
| OD-7 | Email amendment supplied by owner: `PDK/amendments/` text file dated 2026-11-30; same handling as PDK | ADR-0002; input to T-M01-E1 |
| OD-8 | `ZHU.gds`, `VICTOR_TORRES.gds` full test dies; `AIM_RUN_2.gds` one die, top/bottom halves, one family each (owner confirmed) | ADR-0004 |
| OD-11 | Only `AIM_RUN_2.gds` is submitted; `ZHU.gds`, `VICTOR_TORRES.gds` are DRC-clean development dies, never exported | ADR-0004 |
| OD-27 | Foundry question (owner relays to AIM; `tasks/AIM-QUESTIONS.md` Q1): is guide "Drawing Curves" Rule 1 (edge-segment limit) enforced by the golden DRC, and measured how on the manufacturing grid (snapped edges, merged collinear edges)? Large-radius arcs cannot meet it edge-by-edge after grid snapping | CLOSED (owner: not asked of AIM); permanent: meanwhile pre-snap chords at the limit, residual reported as informational (T-M03-E6) |
| OD-30 | `designs/` folder; Zhu RC default point coupler (pulley commented out); Torres Device 1 AND Device 2; heaters on every ring; heater height asked of AIM | ADR-0010, AIM-QUESTIONS Q2 |
| OD-29 | Python 3.14 to 3.12 for the GF+ worker; gdsfactory stays 9.51.0 | ADR-0003 rule 12, T-M03-E7 |
| OD-28 | GF+ checks must pass: package project, PDK renamed `aim_run2_pdk`, `[tool.gdsfactoryplus.pdk]`; GF+ file edits reviewed; no GF+ AI/cloud sim (supersedes OD-26) | ADR-0003 rule 11, T-M03-E7 |
| OD-26 | GDSFactory+ = local viewer only (superseded by OD-28) | ADR-0003 rule 10 |
| OD-25 | `pdk/` restructured like GDSFactory gpdk (get_pdk, layer_map, cross_section, tech, cells); one repo; AIM values local only | T-M03-E5 |
| OD-24 | Owner MATLAB FEM solver is the primary simulation tool; femwell optional cross-check | ADR-0003 rule 9 |
| OD-23 | Purge old commits from GitHub: owner files GitHub Support request (draft in INC-0001) | CLOSED: owner declined (2026-12-08) | INC-0001 |
| OD-21 | Test-band rows use `T` prefix (`T1Ai`, ...) | ADR-0006 |
| OD-22 | Straight-throughs also on `ZHU.gds` and `VICTOR_TORRES.gds` | ADR-0006 |
| OD-15b | Export = official AIM macro, run unchanged in the KLayout GUI at M09; SiEPIC-Tools installed now (owner "yes install it now"); script copy of its steps only as cross-check | T-TOOL-01 |
| OD-20 | Option A: rewrite history and force-push; combined with owner instruction that no commit or push states AI authorship | T-INC-0001-E1 |
| OD-17 | Owner confirms processing of the Distribution Statement F documents is permitted ("yes") | ADR-0002 |
| OD-16 | Facets on left and right die edges only | ADR-0005 |
| OD-18 | Torres dual-bus option A "for now": bus ii on the far side of the main ring | ADR-0005 |
| OD-19 | Zhu Device 2 and Device 3; Torres Device 1 (follows ~100 GHz target) | ADR-0005 |
| OD-13 | NARROWED by ADR-0012 (owner: follow AIM recommended spacing; no gap below it). Was: Owner accepted ADVISOR recommendation: baselines at or above the `GF919cr` recommended space; sweep points below it allowed down to the hard minimum, labeled, with a waiver request if the foundry requires one | T-M01-E1; M06 |
| OD-14 | Heater pads sized for individual DC needle probes (owner: "probably"); exact pad size/pitch labeled "assumed" until confirmed | M03 |
| OD-15a | ZNAM-to-heater distance: guide stack schematic (local G p4-6) dimensions the top cladding and metal thicknesses but not the heater height; design uses a labeled assumption; affects only heater-efficiency estimates | M03 |
| OD-15c | Golden DRC deck: owner says assume AIM runs it before fabrication; the KLayout deck is an initial check only (DRC user guide p1) | M08/M09 |
| OD-12 | `gplugins` permitted, local solvers only; added in M03 after compatibility check | ADR-0003 rule 8 |
| OD-3 | Private GitHub repo `aim-run-2` authorized after M00 verified | ADR-0002 rule 5 |
| OD-9 | `Previous Run/` may be read and checked, never imported | ADR-0002, T-M02-E1 |
| OD-10 | PDK-derived values never committed | ADR-0002 rule 8 |
