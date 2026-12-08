# T-TOOL-01 — Install SiEPIC-Tools in desktop KLayout

- Assignee: ENGINEERING
- Status: APPROVED (owner 2026-12-08: "yes install it now"); starts after T-INC-0001-E1 is done
- Reason: OD-15b. The official AIM export macro (`pymacros/export_for_fabrication.lym`) requires
  SiEPIC-Tools >= 0.3.73 in desktop KLayout 0.30.13.

## Scope
1. Install the latest stable SiEPIC-Tools release into the desktop KLayout user folder
   (`%APPDATA%\KLayout`), by the KLayout package manager mechanism (salt package from the official
   package index or the official SiEPIC-Tools GitHub release). No change to the project's Python
   environment, `pyproject.toml` or `uv.lock`; nothing in the repo except the handoff.
2. Report: installed version, install path, source URL, any extra Python packages SiEPIC-Tools
   installed into KLayout's own Python.
3. Regression: the M01 DRC smoke test (clean and violating layouts) must give the same marker
   categories as before. Batch mode (`-b`) should ignore autorun macros; confirm.
4. Static check only: open nothing in the GUI, do not run the export macro (M09, owner present).
   Confirm that `SiEPIC.__version__` is importable from KLayout's Python in batch mode.
5. Do not modify any PDK file.

## Acceptance
Section in `handoffs/T-TOOL-01.md`; message `DONE T-TOOL-01`.
