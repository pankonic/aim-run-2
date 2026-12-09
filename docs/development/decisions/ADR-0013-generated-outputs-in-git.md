# ADR-0013: Generated outputs (`out/`) tracked in the private repository

- Status: ACCEPTED 2026-12-09 (owner decision)
- Authority: owner. Amends ADR-0002 (confidentiality) for `out/` only.

## Context
`out/` was ignored: it holds the generated dies (GDS with the foundry chip frame read from the PDK at
run time), the local deck reports, manifests, analysis results, previews and the summary slides. These
are AIM-derived. Everything in `out/` is rebuilt by the committed code.

## Decision
The owner asked: "make sure everything is commited and poushed to main includig the out/". ADVISOR
explained that `out/` holds foundry-derived files (the frame in every die, the deck rule categories,
gap values that reveal a spacing rule), that a push is permanent in history even in a private
repository, and that `out/` is reproducible. The owner chose "Push all of out/".

## Consequences
1. `out/` is tracked in the private repository. The repository stays private; no publication.
2. Personal and local absolute paths are still forbidden in every tracked file, `out/` included:
   the deck report header (generator) is written with a path relative to the PDK root.
3. The guards keep `.local/`, `config.local.toml`, credentials and the PDK files themselves out of
   Git. The leak guard and the layout-file rule stay in force for code and documentation; `out/` is
   exempt from them by this decision. Original PDK files (decks, frame file, layer properties, macros)
   are never committed.
4. Images, slides and layouts in `out/` stay unviewed by AI sessions and are never sent to an AI or
   cloud service other than this repository.
5. The foundry export macro is still never run without the owner; no fabrication release.
