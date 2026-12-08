# ADR-0002 — Confidentiality and AI-processing authorization

- Status: APPROVED (rows marked PENDING remain open)
- Date: 2026-12-08
- Authority: Owner for PDK row (verbatim: "you can read everything in the PDK", 2026-12-08);
  ADVISOR for papers row (published material); other rows pending owner

## Authorization matrix (Claude Code / Anthropic processing only)

| Material | Location (relative to `AIM Run 2/`) | Claude may read | Status |
|---|---|---|---|
| Foundry PDK, design guides, DRC deck, macros, frame GDS, waiver template | `PDK/` | Yes | APPROVED by owner |
| Research papers (Zhu et al.; Helgason et al.) | `Papers/` | Yes | APPROVED by ADVISOR: published, public DOIs, owner directed designs from both papers. Owner may revoke. |
| Previous-run code and images | `Previous Run/` | Yes, read and check only; never imported or executed as a dependency | APPROVED by owner 2026-12-08 ("yes that is fine just check not import") |
| Owner MATLAB simulation code and results | `Simulation/` | Yes (owner supplied it for this project, 2026-12-08); read and check; not imported into repo code; running it needs OD-24 | APPROVED by owner supply; not PDK-derived as far as known (ENGINEERING confirms in T-M03-E2) |
| Owner email rule amendment | `PDK/amendments/` (text file, dated 2026-11-30) | Yes (same class as PDK; never committed) | APPROVED: supplied by owner 2026-12-08 inside the authorized `PDK/` folder |

## Distribution restriction (found 2026-12-08; OD-17 resolved: owner confirmed "yes", 2026-12-08)
The design guide and the KLayout DRC user guide carry "DISTRIBUTION STATEMENT F. Further
dissemination only as directed by AFRL/RYDI ... or higher DoD authority" and an RF SUNY/AIM
confidential-and-proprietary notice. The owner's PDK authorization above is recorded as given; the
owner is asked to confirm that it is consistent with this restriction. Until then: no new
categories of PDK material are sent anywhere, and every rule below applies unchanged.

## Rules
1. Authorization covers Claude Code sessions of this project only. No other AI service (OpenAI
   Codex, others) and no connector (Google Drive/Sheets, Claude Docs, artifacts, Apify, web-fetch)
   may receive PDK content, PDK-derived values, layouts, GDS, DRC reports or screenshots.
   Public web searches use generic queries without confidential values.
2. PDK files are immutable. Do not modify, move, rename or redistribute them. The PowerPoint lock
   file `PDK/~$WaiverRequestTemplate.pptx` is left alone.
3. Reading is authorized; disclosure is not. PDK-derived values (layer numbers, rule values, stack
   data, frame geometry) stay out of tracked files and out of the vault. Tracked code loads them at
   run time from the local PDK (`AIM_PDK_ROOT`) or from ignored local configuration. Confidential
   audit records live in `aim-run-2/.local/`. Tracked documents cite them by local-only identifier.
4. Git ignores `out/`, `.local/`, local config, `.env*`, GDS/OAS, DRC reports, logs, caches,
   credentials, and PDK file types (`.lyp .lyt .drc .lydrc .lym`), PDFs and images. A pytest guard
   fails on forbidden tracked files. `.gitignore` is not relied on alone: ADVISOR reviews
   `git ls-files` and history before any push.
5. Remote: owner authorized a private GitHub repository `aim-run-2` (2026-12-08, OD-3 "yes"),
   created only after ADVISOR verifies M00 and reviews `git ls-files` and history. Each later push
   still requires ADVISOR review of tracked content. Visibility stays private; any change is
   owner-only.
6. Leak response: stop, notify ADVISOR and owner, do not rewrite history without owner approval.
7. The Obsidian vault receives no confidential values. Obsidian Sync and Publish are off for the
   vault (owner turned Sync off 2026-12-08, OD-6; ADVISOR verified `core-plugins.json`). Turning
   either on needs the owner.
8. PDK-derived values are never committed, including to the private repository (owner, 2026-12-08,
   OD-10: "no dont do thaat"). They live in `.local/` and ignored local configuration only.
