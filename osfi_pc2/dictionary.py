"""Line-item dictionary for PC2 page 40.08, Summary of investments.

A code such as P400811005 is page 4008, row 110, column 05. Meaning is taken from the
code, because at least one OSFI label in the source file does not match its row.
"""
PAGE = "P4008"

# row: (asset_class, detail, credit_grade, level)
# level: component = adds up into a subtotal or the total; subtotal; total;
#        memo = already included in the lines above, never add it to them
IG, BIG = "Investment grade", "Below investment grade"
ROWS = {
    "010": ("Short term investments", None, None, "component"),
    "110": ("Bonds", "Government - Federal", IG, "component"),
    "115": ("Bonds", "Government - Federal", BIG, "component"),
    "120": ("Bonds", "Government - Provincial", IG, "component"),
    "130": ("Bonds", "Government - Provincial", BIG, "component"),
    "140": ("Bonds", "Municipal, public authority, schools", IG, "component"),
    "150": ("Bonds", "Municipal, public authority, schools", BIG, "component"),
    "160": ("Bonds", "Corporate - Public", IG, "component"),
    "170": ("Bonds", "Corporate - Public", BIG, "component"),
    "180": ("Bonds", "Corporate - Private", IG, "component"),
    "190": ("Bonds", "Corporate - Private", BIG, "component"),
    "199": ("Bonds", "Total bonds and debentures", None, "subtotal"),
    "210": ("Mortgage loans", None, None, "component"),
    "220": ("Preferred shares", "Fixed term", None, "component"),
    "230": ("Preferred shares", "Equity preferred", None, "component"),
    "259": ("Preferred shares", "Total preferred shares", None, "subtotal"),
    "279": ("Common shares", "Total common shares", None, "subtotal"),
    "299": ("Shares", "Total shares (preferred + common)", None, "subtotal"),
    "310": ("Other loans", None, None, "component"),
    "320": ("Other invested assets", None, None, "component"),
    "510": ("Memo", "Out of Canada", None, "memo"),
    "520": ("Memo", "Foreign pay securities", None, "memo"),
    "610": ("Memo", "Largest exposure to an entity or connected group", None, "memo"),
    "620": ("Memo", "2nd largest exposure to an entity or connected group", None, "memo"),
    "630": ("Memo", "Largest pooled holding", None, "memo"),
    "640": ("Memo", "2nd largest pooled holding", None, "memo"),
    "899": ("Total investments", "Total investments", None, "total"),
}

COLUMNS = {
    "05": ("FVTPL", "Fair value through profit or loss"),
    "10": ("FVOCI", "Fair value through other comprehensive income"),
    "15": ("Column 15", "Hedges"),
    "20": ("Column 20", "Hedged items in cash flow hedges"),
    "25": ("Fair value option", "Fair value option, or investment properties at fair value"),
    "30": ("Amortized cost", "Amortized cost"),
    "35": ("Balance sheet value", "Total balance sheet value, columns 05+10+15+20+25+30"),
    "60": ("Impaired amount", "Impaired amount before provisions"),
    "65": ("Market value of amortized cost", "Market value of the amortized cost column"),
}

# How rows roll up. The loader checks these against the data.
ROLLUPS = {
    "199": ["110", "115", "120", "130", "140", "150", "160", "170", "180", "190"],
    "259": ["220", "230"],
    "299": ["259", "279"],
    "899": ["010", "199", "210", "299", "310", "320"],
}

# (quarter, id, row) where OSFI's own columns don't add to its balance sheet value. In Q1 2024 one company's
# corporate private bonds (row 180) have their accounting category reported on the corporate public row (160).
# Balance sheet values, subtotals and totals are not affected.
KNOWN_BREAKS = {("Q1 - 2024", i, r) for i in ("28283", "1000013") for r in ("160", "180")}


def describe(code: str, osfi_label: str) -> dict:
    """Turn a page 40.08 code into its meaning. Raises on a code we don't know."""
    if len(code) != 10 or not code.startswith(PAGE):
        raise ValueError(f"Not a page 40.08 code: {code}")
    row, col = code[5:8], code[8:]
    if row not in ROWS or col not in COLUMNS:
        raise ValueError(f"Unknown page 40.08 line: {code} ({osfi_label})")
    asset_class, detail, grade, level = ROWS[row]
    measure, measure_long = COLUMNS[col]
    line = " - ".join(x for x in (asset_class if asset_class != "Memo" else None, detail, grade) if x)
    note = None
    if grade == IG and "Below Investment Grade" in osfi_label:
        note = "OSFI's label says Below Investment Grade, but row %s is the investment grade row." % row
    return dict(code=code, row_no=row, col_no=col, asset_class=asset_class, detail=detail,
                credit_grade=grade, level=level, measure=measure,
                label=f"{line}, {measure_long}", osfi_label=osfi_label, label_note=note)
