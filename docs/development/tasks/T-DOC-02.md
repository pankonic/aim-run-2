# T-DOC-02 — Project map canvas and annotated file tree

- Milestone: none (documentation support; owner request 2026-12-08)
- Assignee: DOCUMENTATION
- Status: APPROVED (ADVISOR 2026-12-08; plan step waived: low-risk, scope fully specified here)
- Owner request (verbatim): "for the obsidian can you make a asort of map or canvas of this project
  as well as a filetree structure for me to undersand"

## Scope
1. `00 Dashboard/Project Map.canvas` (Obsidian Canvas, JSON Canvas format; core plugin is enabled).
   Readable left to right, grouped boxes, colored by status. Content:
   - People and sessions: Owner (final authority), Chief Advisor, Engineering, Obsidian, with what
     each owns and the approval flow (assignment, plan, review, implement, handoff, verify, close).
   - Milestones M00 to M09 as a chain with dependencies and current status from `STATUS.md`
     (M01 and M02 may overlap; M09 combines into `AIM_RUN_2.gds`).
   - Deliverables: `ZHU.gds`, `VICTOR_TORRES.gds` (full test dies, never submitted) feeding
     `AIM_RUN_2.gds` (one die, top/bottom halves, the only submission).
   - Inputs: PDK, email amendment, Papers, Previous Run, with what each feeds (M01, M02).
   - Confidentiality boundary: what stays local-only (PDK, `.local/`, `out/`, vault) versus what
     goes to the private GitHub repo (sanitized code and records).
   - Open owner decisions (OD list from `STATUS.md`), linked to the milestone each blocks.
   - Embed or link the existing notes (Dashboard, Roadmap, milestone notes, Decision Index, Risk
     Register, Deliverables) as file nodes, so the canvas is a navigation hub.
2. `00 Dashboard/File Tree.md`: annotated tree of the whole `AIM Run 2/` folder.
   - One line per folder and per notable file: what it is, who writes it, and a tag
     `[tracked]` (in git), `[ignored]` (local only), `[confidential]` (never leaves the machine),
     `[read-only]` (never modified).
   - Two parts for `aim-run-2/`: "exists now" (from `git ls-files` and the folder) and "planned"
     (from `CLAUDE.md` §6: `layout/zhu.py`, `victor_torres.py`, `heaters.py`, `sweeps.py`,
     `routing.py`, `die.py`, `viewer.py`, etc.), clearly marked.
   - `.venv/`, caches and `.obsidian/` shown as one line each, not expanded.
   - Short legend at the top. Link it from the Dashboard and the canvas.

## Rules
- File and folder names only; no file contents, no PDK values, no layer numbers, no rule values.
  PDK file names may appear (they are already in `CLAUDE.md`).
- Status values copied from `STATUS.md`; cite its `Updated:` date.
- Read-only access to `aim-run-2/` and the other folders for listing; write only in the vault.

## ADVISOR verification 2026-12-08: VERIFIED
Canvas parsed by ADVISOR: 50 nodes (11 file, 7 group, 32 text), 21 edges, unique ids, no dangling
edges, all file nodes resolve. Value scan of canvas and file tree: no hits. Not checked: rendering
in the Obsidian app (owner to look).

## Acceptance criteria
- Canvas opens as valid JSON Canvas (parse it with a JSON parser before reporting).
- File tree matches the actual folders on the date written.
- Message ADVISOR `DONE T-DOC-02` with both paths and node/line counts.
