# Archive: the AIM_RUN_2 dies

What it was: the combined submission die AIM_RUN_2 (a mix of Zhu and Torres devices with a test band) and its variants
AIM_RUN_2_with_reference and AIM_RUN_2_V1_ROUTED (bundle-routed facets at a tighter pitch).

- `code/aim_run_2.py`: the die script as it stood.
- `out/`: the generated GDS files, deck reports, manifests, reports and verification records of those dies.
- Last commit that built them: `59a0087` (parent of the commit that archived them).

Not maintained. The script reads die definitions from a config file that no longer exists (`configs/aim_run_2.toml`) and may not run
against the current code. The project works with two dies, ZHU and VICTOR_TORRES (see `configs/`). The bundle routing and the facet
pitch it used remain available as die settings (`routed`, `pitch`) in those two config files.
