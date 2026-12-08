# T-M00-D1-DOC — Vault inventory and structure proposal

- Task: T-M00-D1 (milestone M00)
- Author: DOCUMENTATION
- Date: 2026-12-08
- Status: PROPOSED (plan only; awaiting ADVISOR review)
- Vault writes made: none. Vault writes blocked until ADVISOR approves this plan and owner resolves OD-6.
- Inputs read: `CLAUDE(1).md`, ADR-0001..0004, `tasks/T-M00-D1.md`, `STATUS.md` (all dated 2026-12-08), vault `.obsidian/*.json`.

## 1. Inventory of `AIM Run 2/Obsidian/`

Contents: `.obsidian/` only (4 files, all written 2026-12-08 00:56). No notes, no folders, no attachments. Nothing of the owner's to preserve.

| File | Finding |
|---|---|
| `app.json` | `{}` (defaults) |
| `appearance.json` | `showRibbon: false` |
| `core-plugins.json` | see below |
| `workspace.json` | default layout, empty, `lastOpenFiles: []` |

Core plugins relevant to confidentiality:

| Plugin | State | Note |
|---|---|---|
| `sync` | **true (enabled)** | Obsidian Sync. Whether this vault is connected to a remote vault is unknown (OD-6). |
| `publish` | false | Good. |

Evidence on Sync connection: `.obsidian/` contains no Sync-specific config or account file. This is weak evidence that the vault is not connected. It is not proof: connection state is held by the Obsidian app and the owner's account, not necessarily in these files. I treat Sync as possibly connected until the owner confirms.

Other enabled plugins that matter for the structure: `properties`, `templates`, `bases`, `graph`, `backlink`, `daily-notes`, `file-recovery`, `canvas`. Community plugins: none (no `community-plugins.json`). I propose none.

Not read: PDK, Papers, Previous Run (not needed for this task).

## 2. Constraints that shape the proposal

- ADR-0002 rule 7: no confidential values in the vault; no notes written until OD-6 is resolved.
- ADR-0002 rule 3: PDK-derived values (layer numbers, rule values, stack data, frame geometry) stay out. Notes cite local-only identifiers only.
- ADR-0001 rule 3: `STATUS.md` is the single authoritative status source (ADVISOR writes). The vault mirrors it. The vault never originates a status.
- `CLAUDE.md` §10 statuses only: PROPOSED, APPROVED, IN_PROGRESS, REVIEW, BLOCKED, VERIFIED, CLOSED. STATUS.md also uses QUEUED; I will mirror its wording exactly and not introduce others.
- No external connectors (Docs, Drive, artifacts) for any vault content (ADR-0002 rule 1).

## 3. Recommendation on OD-6 (input for ADVISOR / owner)

Recommend the owner either (a) confirms the vault is not connected to a remote vault, or (b) disables the `sync` core plugin in Obsidian (Settings, Core plugins). Disabling the plugin is an owner action in the app. I will not edit `core-plugins.json` myself: it is vault configuration, outside my approved write scope, and Obsidian rewrites it anyway.

Until then: zero vault writes. After OD-6 is resolved as "not connected / disabled", the proposal below can proceed. If the owner wants Sync kept on, ADVISOR should ask the owner for an explicit decision, because sanitized notes would then leave the machine.

## 4. Proposed folder structure (`CLAUDE.md` §11)

Created only when the first note for it exists. Folders for later milestones are not pre-created.

```text
Obsidian/
  00 Dashboard/
  01 Roadmap/
  02 Milestones/
  03 Decisions/
  04 Research/        (created at M02 handoff)
  05 Design/          (created at M03/M04 handoff)
  06 Verification/    (created at M08 handoff)
  07 Risks/
  08 Handoffs/
  09 Fabrication/
  _templates/         (not in §11; proposed addition, see §5)
```

Naming: `Title Case.md` for single notes; `Mxx - Title.md` for milestones; `ADR-000x - Title.md` for decisions. Internal links use `[[wikilinks]]` by note name. Repository files are cited as plain relative paths in backticks (not links; the repo is outside the vault).

## 5. Frontmatter template

Per `CLAUDE.md` §11 (id, status, owner, updated, dependencies), plus `source` so every note names the record it mirrors.

```yaml
---
id: M00            # stable ID: Mxx, ADR-xxxx, T-Mxx-xx, R-xx, OD-x, DASH, ROADMAP
type: milestone    # dashboard | roadmap | milestone | decision-index | risk-register | deliverables | handoff-index
status: IN_PROGRESS  # copied verbatim from STATUS.md or the ADR; never invented
owner: ADVISOR     # owner of the SOURCE record, not of the vault note
updated: 2026-12-08  # date of the last vault edit
dependencies: []   # list of IDs, e.g. [M00]
source: docs/development/STATUS.md   # repo record this note mirrors
tags: [aim-run-2]
---
```

Rules: `status` always equals the source record on the `updated` date. A note whose source changed after `updated` is stale and must be flagged to ADVISOR. No checkbox is ticked without a VERIFIED/CLOSED status in the source plus a cited evidence record.

Stored as `_templates/Note.md` (enables the `templates` core plugin).

## 6. Proposed first notes (all start from STATUS.md of 2026-12-08)

| # | Path | id | type | status | owner | dependencies | source |
|---|---|---|---|---|---|---|---|
| 1 | `_templates/Note.md` | n/a | template | n/a | n/a | n/a | n/a |
| 2 | `00 Dashboard/Dashboard.md` | DASH | dashboard | mirrors STATUS | ADVISOR | [ROADMAP, RISKS, DECISIONS] | `docs/development/STATUS.md` |
| 3 | `01 Roadmap/Roadmap.md` | ROADMAP | roadmap | mirrors STATUS | ADVISOR | [M00..M09] | `STATUS.md`; ADR-0004; `CLAUDE.md` §9 |
| 4 | `02 Milestones/M00 - Workspace and Environment.md` | M00 | milestone | IN_PROGRESS | ADVISOR | [] | `STATUS.md`; `tasks/T-M00-E1.md`, `T-M00-D1.md` |
| 5 | `03 Decisions/Decision Index.md` | DECISIONS | decision-index | n/a (index) | ADVISOR | [ADR-0001..0004] | `docs/development/decisions/` |
| 6 | `07 Risks/Risk Register.md` | RISKS | risk-register | n/a (register) | ADVISOR | [M00, M01, M07] | task `T-M00-D1.md`; ADR-0004 |
| 7 | `09 Fabrication/Deliverables.md` | DELIV | deliverables | PROPOSED | ADVISOR | [M07, M08, M09] | ADR-0004; OD-8 |
| 8 | `08 Handoffs/Handoff Index.md` | HANDOFFS | handoff-index | n/a (index) | DOCUMENTATION | [M00] | `docs/development/handoffs/` |

Contents:

1. **Template.** The §5 frontmatter plus empty headings: Summary, Status evidence, Links.
2. **Dashboard.** Milestone table copied from STATUS.md (M00 IN_PROGRESS: plans requested; M01/M02 QUEUED; M03-M09 PROPOSED), task table (T-M00-E1, T-M00-D1 PROPOSED; T-M01-E1, T-M02-E1 QUEUED), open owner decisions OD-3, OD-6..OD-10 with ADVISOR recommendations, top risks, and an "As of STATUS.md dated 2026-12-08" line. States "No milestone advances automatically." Links to every note below. No percentages, no "done" markers.
3. **Roadmap.** M00-M09 with scope from ADR-0004 and exit evidence from `CLAUDE.md` §9. Status column copied from STATUS.md. Dependency notes as stated there (M01/M02 queued after M00 verified, may overlap). Each row links to its milestone note once that exists; until then plain text.
4. **M00 milestone note.** Scope (repo, environment, smoke test, coordination), exit evidence from `CLAUDE.md` §9 (authorized paths, privacy, dependency lock, startup smoke test). Checklist items all unticked, each labeled with the evidence needed (commit, test result, ADVISOR verification). Tasks: T-M00-E1, T-M00-D1 with their STATUS values. Notes M01-M09 stubs are not created now; one is created per milestone when ADVISOR assigns it.
5. **Decision index.** One row per ADR: ID, title, status (ADR-0001 APPROVED; ADR-0002 APPROVED, PENDING rows open; ADR-0003 APPROVED; ADR-0004 APPROVED, OD-8 open), date, authority, one-line decision, repo path. Not copies of the ADRs. Quotes of owner directives only where the ADR already contains them verbatim. Open owner decisions table follows STATUS.md.
6. **Risk register.** Columns: ID, risk, source, likelihood/impact (blank until ADVISOR/owner rates them, I will not guess), mitigation owner, status, linked milestone. Seeds (statuses all OPEN, none assessed):
   - R-01 Die 6000 x 8500 µm (51 mm²) not yet checked against the `frame_50mm2` frame. Source: `CLAUDE.md` §4. Milestone M01. Note: records the die size (owner-selected) and the frame file name only; no frame geometry.
   - R-02 Owner email rule amendment not supplied (OD-7); amendment rules unverified. M01.
   - R-03 KLayout batch mode/DRC invocation unverified (KLayout 0.30.13 vs PDK requirement). M01, M08. Version is from ADR-0003, not PDK-derived.
   - R-04 Facet capacity limits device count: 127 µm pitch on 8500 µm facets, roughly 66 ports per facet with 100 µm end margins, about 33 four-port devices before other constraints (`CLAUDE.md` §7). Do not promise this capacity. M07.
   - R-05 GDSFactory has no global placement optimizer; density relies on a project search script (ADR-0004). M07.
   - R-06 (proposed addition, ADVISOR to accept or drop) Vault Sync status unresolved, OD-6. M00.
   - R-07 (proposed addition) Deliverable interpretation open, OD-8: full-die vs block layouts. M07, M09.
   - R-08 (proposed addition) `Previous Run/` and email not authorized for reading (ADR-0002 PENDING), could affect the M02 reuse audit. M02.
7. **Deliverables note.** Table for `ZHU.gds`, `VICTOR_TORRES.gds`, `AIM_RUN_2.gds` per ADR-0004: contents, planned milestone, status PROPOSED, gating (build ZHU and VICTOR_TORRES first, combine only after both accepted, fabrication release only by owner, never auto-submitted). Fabrication-readiness checklist from `CLAUDE.md` §8/§9, all items unticked and labeled "not started". Open: OD-8. Files are cited by name only; no GDS is linked or embedded.
8. **Handoff index.** Table of handoff records in the repo (this file first): task, author, date, status, repo path. Mirrors repo only.

Not proposed now: Research, Design and Verification notes (no content exists; created from engineering handoffs per §11 and ADR-0001), meeting notes, daily notes.

## 7. Confidentiality check of this proposal

- No layer numbers, rule values, stack data, frame geometry, GDS, DRC output or screenshots appear in any proposed note.
- Values that do appear come from owner/ADVISOR records, not the PDK: die size 6000 x 8500 µm, 127 µm pitch, 100 µm margins, 750 nm SiN, KLayout 0.30.13.
- Paper citations (Zhu; Helgason) are public DOIs and belong in the later Research notes only.
- PDK-related file names (for example `frame_50mm2`) appear as names, taken from `CLAUDE.md` and the task file, not read from the PDK.
- Open question for ADVISOR: is the 750 nm SiN thickness from `CLAUDE.md` §5 acceptable in the vault? It is an owner-selected target in the tracked governance file, so I assume yes. I will omit it from the vault if you say otherwise.

## 8. Acceptance criteria (from `T-M00-D1.md`)

| Criterion | Result |
|---|---|
| Every proposed note listed with path and frontmatter | Yes (§6, template in §5) |
| No milestone shown complete; statuses match STATUS.md | Yes: all notes copy STATUS.md of 2026-12-08 |
| No PDK-derived values | Yes (§7) |

## 9. Decisions requested

1. ADVISOR: approve, revise or reject the structure (§4), template (§5) and note list (§6). Include or drop R-06..R-08.
2. ADVISOR: confirm the added `_templates/` folder and the `source` and `type` frontmatter fields.
3. Owner (via ADVISOR): resolve OD-6 first; recommendation in §3.
4. ADVISOR: confirm that after approval and OD-6 I may write the eight items in §6 under a new task ID, and that I refresh the vault only after STATUS.md changes, citing its date.

## 10. Not done / limits

- No vault file created, moved or deleted. No vault note exists to check against.
- Obsidian Sync connection state not verified; only the plugin flag was read.
- Obsidian was not opened; I do not know whether any app state outside `.obsidian/` exists.
- Statuses reflect STATUS.md on 2026-12-08. I have not verified any engineering claim, and none is recorded.

## Completion (2026-12-08)

Authorization: ADVISOR `GO T-M00-D1` after OD-6 resolved. Before writing I re-read `STATUS.md` (Updated 2026-12-08) and ADR-0002 (current text) and confirmed `"sync": false`, `"publish": false` in the vault `core-plugins.json`.

Created (all under `AIM Run 2/Obsidian/`):
1. `_templates/Note.md`
2. `00 Dashboard/Dashboard.md`
3. `01 Roadmap/Roadmap.md`
4. `02 Milestones/M00 - Workspace and Environment.md`
5. `03 Decisions/Decision Index.md`
6. `07 Risks/Risk Register.md`
7. `09 Fabrication/Deliverables.md`
8. `08 Handoffs/Handoff Index.md`

Deviations and judgment calls for ADVISOR review:
- R-06 set to CLOSED with the OD-6 resolution, as instructed.
- **R-08 also set to CLOSED** (as to `Previous Run/`: OD-9 and ADR-0002 allow read-and-check only). Not explicitly instructed; the email part is tracked by R-02. ADVISOR to confirm or reopen.
- STATUS.md still shows M00 as "IN_PROGRESS: plans requested"; mirrored verbatim (wording is stale relative to the task table, flagged here, not edited).
- Dashboard shows T-M00-D1 next action as "Vault items created; awaiting ADVISOR verification" (STATUS.md says "Create 8 vault items, then DONE").
- Handoff Index lists `handoffs/M00.md` as "expected"; file does not exist yet.

Checks: no PDK-derived values in any note (layer numbers, rule values, stack data and frame geometry absent). 750 nm SiN appears only as owner-selected. All checkboxes unticked. No other vault file or repo file changed. Not checked: rendering in the Obsidian app (not opened).
