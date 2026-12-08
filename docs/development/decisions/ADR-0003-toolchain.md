# ADR-0003 — Toolchain and permitted dependencies

- Status: APPROVED
- Date: 2026-12-08
- Authority: Owner directive, 2026-12-08 (verbatim: "Do not use MRDK or PICFlow at all, only use
  GDSFactory and Klayout stuff, i do not want to use any custom libraries at all that ive made in
  the past. Use the latest stable version of GDSFactory and whaatever version of Python that goes
  with")

## Decision
1. GDSFactory: latest stable release on PyPI at environment creation (no pre-release). ENGINEERING
   records the exact version and release date.
2. Python: the newest Python version supported by that GDSFactory release and by its resolved
   dependencies (kfactory, klayout wheels) on Windows x86_64. ENGINEERING shows the evidence
   (package metadata `requires-python`, wheel availability) before pinning.
3. Environment: uv, `pyproject.toml`, one committed `uv.lock`, `.python-version`.
4. Forbidden: `mrdk`, `picflow`, `mrdk-playground`, GF+, and any other owner-authored library.
   The ecosystem baseline in the root `CLAUDE.md` (Python 3.12, gdsfactory `>=9.51,<10`) does not
   apply to this project.
5. Permitted runtime dependencies: `gdsfactory` and what it pulls in (including `kfactory`,
   `klayout`). Dev-only: `pytest`, `ruff`. Any other runtime dependency, including GDSFactory
   plugins (`gplugins`) or simulation packages, needs an ADVISOR decision first; anything outside
   the GDSFactory/KLayout family needs the owner.
6. KLayout desktop 0.30.13 is installed at `%APPDATA%\KLayout\klayout_app.exe`. ENGINEERING checks
   it against the PDK's stated KLayout requirement during M01.
8. Amendment 2026-12-08 (owner, OD-12: "you can use gplugins"): `gplugins` is permitted, with
   local solvers only (e.g. femwell). Cloud solvers (e.g. Tidy3D) are not authorized: they would
   send the process stack to an external service (ADR-0002 rule 1). ENGINEERING verifies
   compatibility with Python 3.14 and gdsfactory 9.51.0 before adding it; an incompatibility goes
   back to ADVISOR, never a silent downgrade.
7. Project code written for this repository (placement search, verification scripts) is allowed;
   it stays inside `aim-run-2` and is not a reusable library.

## Amendment 2026-12-08 (OD-24, owner: "yes do thaat")
9. The owner's MATLAB FEM solver (`AIM Run 2/Simulation/`) is the project's primary simulation
   tool for dispersion and coupling (D_int, ring-bus, pulley, ring-ring vs gap). It is an analysis
   tool run outside the design code (`matlab -batch`), not a library imported by `aim-run-2`;
   `Simulation/` itself is never modified, and copies or wrappers stay in ignored `.local/` or
   `out/`. Results are labeled "simulated (owner MATLAB FEM)". Any PDK-derived inputs (stack
   thicknesses, indices from the guide) are passed from ignored local configuration and are not
   listed in tracked results. femwell (rule 8) is optional, for an independent cross-check only.

## Amendment 2026-12-08 (OD-26, owner: "viewing layouts")
10. GDSFactory+ may be used by the owner as a local layout viewer only. It is not part of the
    project environment: no `[tool.gdsfactoryplus]` entry, no Python change, no PDK packaging,
    and its environment actions (Sync UV environment, Add package, Remove .venv) are not used on
    `aim-run-2`. Its files (`.vscode/`, `build/`) stay untracked. Telemetry stays disabled.
    Preferred viewer for AIM layouts remains desktop KLayout with the official `.lyp` (offline,
    correct AIM layer colours); the project viewer CLI (`layout/viewer.py` per CLAUDE.md §6)
    launches KLayout. Any GF+ cloud feature (remote simulation, AI, sharing) needs an ADR-0002
    review first.

## Amendment 2026-12-08 (OD-28 supersedes rule 10; owner: "i need these checks to pass", then "yes i approve")
11. GDSFactory+ health checks must pass in `aim-run-2`. Rule 10 (viewer only) is replaced by:
    - the project is packaged (Hatchling) and installs itself editable; the PDK module is renamed
      `pdk` to `aim_run2_pdk` (`pdk` is a taken PyPI name; `aim_run2_pdk` returned 404 on
      PyPI 2026-12-08) and exposes `PDK`; `[tool.gdsfactoryplus.pdk] name = "aim_run2_pdk"`;
    - AIM values still load only from ignored local files; `layout/` stays PDK-agnostic;
    - GF+ may add its managed SDK constraint to `pyproject.toml`/`uv.lock`; every such change
      is reviewed by ENGINEERING and ADVISOR before commit (incident 2026-12-08: GF+ added the
      unrelated PyPI package `null` when the PDK name was unset; reverted);
    - owner does not use "Install PDK", "Add package" or "Remove .venv" without ADVISOR review;
    - GF+ AI assistant (ChipMonk) and cloud simulation are not used (ADR-0002 rule 1; the AI
      re-sends file contents to a hosted model); local DRC and licence checks are allowed;
    - Python stays 3.14 unless Worker Health fails on it; a 3.12 change needs a separate owner yes.
