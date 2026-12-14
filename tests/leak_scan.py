"""Leak scanner: finds foundry-derived numbers in tracked text. Pure functions, no PDK data inside."""

import re

UNITS = r"(?:µm²|um²|µm2|um2|µm|um|nm|mm²|mm2|mm|Ω|ohm)"
KEYWORDS = re.compile(
    r"width|space|spacing|gap|enclos|via(?![A-Za-z])|pads?(?![A-Za-z])|min(?![A-Za-z(])|max(?![A-Za-z(])|grid|dbu|database|thick|resist|"
    r"area|overlap|extension|opening|dicing|keepout|keep-out|sheet|clearance|within|inside|stack|frame",
    re.IGNORECASE,
)
RULE_ID = re.compile(r"\bGF\d{3}[a-z0-9,.]*", re.IGNORECASE)
NUMBER = re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)(?![\w.]*\d)")
# Owner-selected or published values that may appear in tracked text: (value, unit regex).
# Each entry was chosen by the owner or comes from a paper, not from the foundry PDK.
# Third item: optional regex the line must also contain (keeps a coincidental foundry value detectable).
ALLOW = [
    (0.2, r"µm", ""),  # owner: inverse-taper tip width
    (300, r"µm", ""),  # owner: taper length
    (127, r"µm", ""),  # owner: facet pitch
    (750, r"nm", ""),  # owner and amendment: SiN thickness
    (100, r"GHz", ""),  # owner: main-ring FSR target
    (100, r"µm", r"margin"),  # owner: facet end margin (CLAUDE.md section 7)
    (6000, r"µm", ""),  # owner: proposed die width
    (8500, r"µm", ""),  # owner: proposed die height
    (51, r"mm", ""),  # owner: die area quoted in CLAUDE.md section 4
]
# Lines that cite a published source (paper figure/page) are exempt: paper values may coincide with rule values.
# A line may carry the comment "# owner", "# assumed" or "# test" (a source comment in configs/ or a code comment) to be exempt; reviewers check each use.
PUBLISHED = re.compile(
    r'\b(?:Z|H) (?:p\d|Methods|Fig|PDF)|\bSI Sec|\bSI p\d|(?:# |<!-- )(?:owner|assumed|test|published)\b'
)


# A code line marked "# simulated value" is exempt only when it holds no rule wording: a value taken from a simulation table may coincide
# with a rule value, but a line that talks about rules never gets the exemption. Reviewers check each use.
SIMULATED = re.compile(r'(?:# |<!-- )simulated\b')  # also the HTML comment form, for docs/parameters/narrative.html
RULE_WORDING = re.compile(r"recommend|minimum|\brules?\b|\bDRC\b|\bGF\d{3}", re.IGNORECASE)


def _allowed(value: float, after: str, line: str) -> bool:
    return any(
        value == v and re.match(rf"[\s/\d.,~]*{u}", after) and re.search(ctx, line, re.IGNORECASE)
        for v, u, ctx in ALLOW
    )


def _near_keyword(line: str, start: int, after: str = "", code: bool = False) -> bool:
    """Small integers count when a keyword or rule ID sits within 20 characters before the number (anywhere on the line in code).

    In code the same holds for assignments, comparisons and arithmetic; only indexing and range() are skipped.
    """
    before = line[max(0, start - 20) : start]
    if code and (re.search(r"(\[|range\()\s*$", before) or re.match(r"\s*\]", after)):
        return False
    scope = line if code else before  # in code any keyword on the same line counts
    return bool(KEYWORDS.search(scope) or RULE_ID.search(scope))


def find_leaks(
    text: str,
    numbers: set[float],
    layer_pairs: set[tuple[int, int]] = frozenset(),
    code: bool = False,
):
    """Return (line_number, reason) for lines holding a foundry number next to a rule keyword, rule ID or unit."""
    hits = []
    for n, line in enumerate(text.splitlines(), 1):
        if PUBLISHED.search(line):
            continue
        if SIMULATED.search(line) and not RULE_WORDING.search(line):
            continue
        for a, b in layer_pairs:
            if re.search(rf"(?<!\d){a}\s*[/,]\s*{b}(?!\d)", line):
                hits.append((n, "layer/datatype pair"))
        for m in NUMBER.finditer(line):
            value = float(m.group(1))
            if value not in numbers:
                continue
            after = line[m.end() :]
            if _allowed(value, after, line):
                continue
            if re.match(rf"\s*{UNITS}", after):
                hits.append((n, "number with length unit"))
            elif value != int(value) or value >= 100:
                if RULE_ID.search(line) or KEYWORDS.search(line):
                    hits.append((n, "number near rule keyword or ID"))
            elif re.match(r"\s*%", after):
                continue  # a percentage is not a foundry length or area
            elif _near_keyword(line, m.start(), after, code):
                hits.append((n, "small integer right after rule keyword or ID"))
    return hits


def scan_files(root, files, numbers, layer_pairs=frozenset(), skip=()):
    """Scan text files under root; return {file: [(line, reason)]} (never the matched values)."""
    bad = {}
    for f in files:
        if f.endswith(tuple(skip)):
            continue
        try:
            text = (root / f).read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        hits = find_leaks(text, numbers, layer_pairs, code=f.endswith(".py"))
        if hits:
            bad[f] = hits
    return bad
