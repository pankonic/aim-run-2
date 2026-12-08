# T-DES-01 — `designs/` folder: one script per design, writing GDS

- Milestones: M04/M05 (device scripts), extended in M07/M09 (full dies)
- Assignee: ENGINEERING
- Status: APPROVED (owner directive ADR-0010, ADVISOR 2026-12-08)
- Dependencies: T-M03-E7 (package name `aim_run2_pdk`), M04/M05 factories
- Allowed files: `designs/*.py`, `designs/README.md`, `tests/test_designs.py`, `.gitignore`

## Scope
1. `designs/zhu.py`: activates the PDK, builds Zhu Device 2 and Device 3 with labeled parameters
   (simulated / published / owner target / test placeholder), RC coupler = point (active) with
   the pulley version directly below as commented-out code; NR = pulley; heaters on both rings;
   writes `out/designs/zhu_dev2.gds`, `out/designs/zhu_dev3.gds` (and a combined preview cell).
2. `designs/victor_torres.py`: Device 1 and Device 2, reference and option A (second bus);
   heaters on both rings; writes `out/designs/victor_torres_dev1[_dual].gds`,
   `..._dev2[_dual].gds`.
3. Each script runs as `uv run python designs/<name>.py` and prints the output paths; optional
   `--show` opens KLayout with the official `.lyp` (viewer helper from `layout/viewer.py` or the
   PDK package, discovered KLayout path; report honestly if it cannot launch).
4. Values: until MATLAB phase 2 results are approved, placeholders are clearly marked
   `# placeholder (test value, not a design value)`; afterwards replaced with simulated values
   labeled with their T-M03-E2 run id.
5. Test: `tests/test_designs.py` runs each script's build function (not the file write) under the
   real PDK when available and checks the components build and write to a temp dir.
6. Later: `designs/zhu_die.py` / `victor_torres_die.py` / `aim_run_2.py` for the full dies (M07).

## Addition 2026-12-08 (owner: "once they get labeled you can put together a maanifest of what labels go what device and what eh parameters are")
7. Each script writes `out/designs/<name>.manifest.json` and `.csv` next to its GDS: one row per
   facet port with the label text, side, bus, port name, position, device and variant, bus role,
   coupled ring(s), every device parameter with its provenance label, and the geometry hash. A
   test checks the manifest against the GDS labels. M07 extends it to the full dies. Manifests stay
   in ignored `out/`.
