# ADR-0014: Foundry KLayout files tracked in the private repository

- Status: ACCEPTED 2026-12-09 (owner decision)
- Authority: owner. Amends ADR-0002 (confidentiality) and ADR-0013 consequence 3 for `aim_run2_pdk/klayout/` only.

## Context
The original foundry KLayout files (layer properties, technology file, DRC deck and its switch files, chip frame
library and frame GDS, export macro) were kept outside Git. The owner committed them from another device under
`aim_run2_pdk/klayout/` (commit "Add foundry KLayout PDK files under aim_run2_pdk/klayout (owner-authorized)") and
pointed the PDK root at that folder. On 2026-12-09 the owner asked ADVISOR to record the decision and update the guards.

## Decision
The nine foundry KLayout files under `aim_run2_pdk/klayout/` are tracked in the private repository, unmodified.

## Consequences
1. The repository stays private; no publication, no release, no visibility change.
2. The files are originals: they are never edited, reformatted or regenerated. A path or value inside them is left as is.
3. The guards exempt exactly `aim_run2_pdk/klayout/` from the PDK-original, extension, local-path and leak rules.
   Every other folder keeps those rules, and PDK files placed anywhere else still fail.
4. AI sessions still never read, print or quote these files, and never send them to an AI or cloud service.
   Code reads them at run time; tool output about them shows file names and counts only.
5. No tracked code or documentation outside this folder may hold a value read from them (rule values stay
   run-time reads).
6. The foundry export macro is still never run without the owner; no fabrication release.
