# ADR-0001 — Governance, roles and coordination

- Status: APPROVED
- Date: 2026-12-08
- Authority: Owner (session setup and role assignment, 2026-12-08); recorded by ADVISOR
- Supersedes: none

## Context
AIM Run 2 is run by three Claude Code sessions under `CLAUDE.md` (currently stored as `CLAUDE(1).md`;
renamed to `CLAUDE.md` under T-M00-E1). The project sits inside the owner's Photonics folder, whose root
`CLAUDE.md` describes a separate ecosystem supervisor and the MRDK/PICFlow libraries.

## Decision
1. Roles: ADVISOR = session "Chief Advisor"; ENGINEERING = session "Engineering";
   DOCUMENTATION = session "Obsidian". The owner retains authority over research objectives,
   fabrication requirements, significant design decisions and fabrication release.
2. AIM Run 2 approvals come from ADVISOR (delegated, routine scope) and the owner only. The root
   Photonics Supervisor is not part of this project's approval chain. Root ecosystem standards
   apply only where this project's `CLAUDE.md` and ADRs are silent; ADR-0003 overrides the
   ecosystem toolchain baseline for this project.
3. Authoritative records: `aim-run-2/docs/development/` (sanitized, tracked).
   - ADVISOR writes: `STATUS.md`, `tasks/`, `decisions/`.
   - ENGINEERING writes: `plans/Mxx.md`, `handoffs/Mxx.md`, and everything else in `aim-run-2/`.
     ENGINEERING commits ADVISOR records unchanged.
   - DOCUMENTATION writes: `AIM Run 2/Obsidian/` and `docs/development/handoffs/<task>-DOC.md`.
   - Confidential coordination content: `aim-run-2/.local/coordination/` (git-ignored).
4. Notification: SendMessage between named sessions. A message carries a task ID and a file path;
   the recipient replies `ACK <task>`. Messages are never approvals; only files are authoritative.
   Fallback: owner relays by hand.
5. Workflow per `CLAUDE.md` §10: assignment → plan → ADVISOR review → owner approval if required →
   written authorization → implementation → tests → handoff → ADVISOR verification →
   documentation update → close → STOP.

## Consequences
No file has two writers. A session that finds a record it does not own out of date reports it to
ADVISOR instead of editing it.

## Amendment 2026-12-08: parallel engineering (owner request)
Owner: "can you write any of the python code in other parallel sessions to speed this up?"
ENGINEERING may run Claude Code subagents in isolated git worktrees for independent file sets
(one subagent per file set, no shared files). Subagents never commit to `main` or push;
ENGINEERING reviews each diff, runs full pytest and the leak guard, merges, and remains the single
accountable writer. ADR-0002 confidentiality and the no-AI-attribution rule apply to subagents.
