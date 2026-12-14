"""Paths the owner authorized to be tracked although they hold foundry-derived or local material (decision 2026-12-14).

Every guard that scans or forbids tracked files uses this one list; anything else stays forbidden.
"""

FOUNDRY_KLAYOUT = "aim_run2_pdk/klayout/"  # foundry KLayout files, never edited
FOUNDRY_DOCS = "aim_run2_pdk/foundry_docs/"  # foundry documents, copied byte for byte
RULES_FILE = ".local/rules.local.toml"  # local rule values, never read by AI sessions
SIM_DIR = ".local/sim/"  # simulation scripts and results
BUILD_GDS = "build/gds/"  # gdsfactory cell cache
OWNER_TRACKED = (FOUNDRY_KLAYOUT, FOUNDRY_DOCS, RULES_FILE, SIM_DIR, BUILD_GDS)


def is_owner_tracked(path: str) -> bool:
    """True for exactly the authorized paths: the folders by prefix, the rules file by name."""
    return path == RULES_FILE or path.startswith(tuple(p for p in OWNER_TRACKED if p.endswith("/")))
