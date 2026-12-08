# T-REL-02: Code-only review archive (after project completion)

- Milestone: after M09 (project close)
- Assignee: ENGINEERING
- Status: PLANNED. Timing changed by owner 2026-12-08: run at the end of the FIRST pass through M04 to M09 (before the second pass), verbatim: "once you are done with this inital set of milestones M04 to M09, can yo do the git archive to a zip so i can send the pytho code needed to crate all of this nothing else to other people?"
- Owner directive (verbatim): "after this whole project is done, do the git archive"

## Scope
Create a code-only archive for an external reviewer, from committed files only:

```
git archive -o ../aim-run-2-code.zip HEAD layout designs aim_run2_pdk main.py pyproject.toml uv.lock .python-version config.example.toml rules.example.toml
```

## Excluded (never in the archive)
`tests/` (owner: "nothing else"), `README.md`, `out/`, `.local/`, `scripts/`, the `PDK/` folder, `.venv/`, `.claude/`, `docs/`, `CLAUDE.md`, any GDS/OAS, DRC reports, logs.

## Before creating it
1. Leak guard and real-value scan clean on the final commit (ADVISOR review).
2. List the archive contents (`tar -tf` / zip listing) and confirm that no excluded path appears.
3. Owner confirms that the AIM agreement permits sharing the AIM layer names and file-name references that remain in the code.
4. The archive is written outside the repository and never committed. Owner directive 2026-12-08 (verbatim quote kept locally, as it names a personal folder): save the zip to the Documents folder inside the owner's OneDrive and confirm the sync. It is copied to the owner's OneDrive Documents folder (the owner authorizes the OneDrive cloud sync of this code-only archive). After copying, the session checks that the OneDrive client is running and reports the file's sync state. It does not change OneDrive settings. The owner sends it to others.

Addition 2026-12-08: once `analysis/` exists (T-M08-E2), it is added to the archive list as part
of "the python code needed to create all of this".
