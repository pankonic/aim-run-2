# Handoff T-TOOL-01: SiEPIC-Tools verification (ENGINEERING)

Date: 2026-12-08. Status: REVIEW. Verification only: ENGINEERING installed, updated and removed nothing. The owner installed the package through the
KLayout package manager (GUI). The export macro was not run. No PDK file was modified (hashes of all 12 PDK files rechecked: unchanged).

## What is installed (read from the KLayout user folder)
| Item | Value |
|---|---|
| Package | `siepic_tools`, grain version 0.5.31 (satisfies the export macro's minimum of 0.3.73) |
| Location | `<user home>\KLayout\salt\siepic_tools` (KLayout user folder, not the program folder) |
| Companion salt packages | `Python_packages_for_KLayout`, `xsection` |
| Python used by KLayout batch mode | KLayout's own bundled Python 3.11.6, separate from the project's Python 3.14 environment |
| Project environment | unchanged (`pyproject.toml` and `uv.lock` untouched) |

## Checks
| # | Check | Result |
|---|---|---|
| 1 | `import SiEPIC` in `klayout_app.exe -b -r <script>` | works; `SiEPIC.__version__` = 0.5.31. Same with `-b -rx -nc` |
| 2 | M01 DRC smoke test re-run through the same wrapper and official deck (clean and violating layouts) | marker categories and counts identical to the M01 baseline for both layouts (clean: one expected recommended-space marker only; violating: the same nine categories with the same counts; 104 rule categories created) |
| 3 | Salt autorun macros in batch mode | batch mode (`-b` implies `-rx`) loads no implicit macros; the deck result is unchanged, so autorun macros do not alter batch DRC |

## Observations for ADVISOR
1. Importing `SiEPIC` in batch mode prints a version check ("SiEPIC-Tools is up to date (0.5.31 vs 0.5.31)", about 0.6 to 0.8 s), so it contacts the internet on import. No design data is sent by that call as far as the output shows; I did not inspect network traffic.
   If offline operation is wanted for M08/M09, the owner can disable the package's update check; not changed here.
2. The first line of output on every SiEPIC import is that version message; scripts that parse KLayout batch output must tolerate it.
3. The export macro still has the issues noted in the M01 handoff (it is a GUI-only macro and the code was read statically). Its SiEPIC version prerequisite is now met. A dry run needs the owner (M09).

## Not done
Export macro not run; no GUI opened by ENGINEERING; nothing installed or changed.
