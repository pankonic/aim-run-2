# T-REL-02: Code-only review archive (after project completion)

- Milestone: after M09 (project close)
- Assignee: ENGINEERING
- Status: PLANNED (owner directive 2026-12-08; starts only after M09 is closed)
- Owner directive (verbatim): "after this whole project is done, do the git archive"

## Scope
Create a code-only archive for an external reviewer, from committed files only:

```
git archive -o ../aim-run-2-code.zip HEAD layout designs aim_run2_pdk tests main.py pyproject.toml uv.lock
```

## Excluded (never in the archive)
`out/`, `.local/`, the `PDK/` folder, `.venv/`, `.claude/`, `docs/`, `CLAUDE.md`, any GDS/OAS, DRC reports, logs.

## Before creating it
1. Leak guard and real-value scan clean on the final commit (ADVISOR review).
2. List the archive contents (`tar -tf` / zip listing) and confirm that no excluded path appears.
3. Owner confirms that the AIM agreement permits sharing the AIM layer names and file-name references that remain in the code.
4. The archive is written outside the repository and is never committed or uploaded by a session. The owner sends it.
