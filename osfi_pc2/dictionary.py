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


# ---- Balance sheet, pages 92.10 (assets) and 92.11 (liabilities and equity)
# A code is the page, the row and a two-digit column: P92101401 is page 92.10, row 14, column 01, the current period.
# Column 03 repeats the previous year-end, often restated. It is left out, so a quarter has one figure per line.
ASSETS, LIABILITIES = "P9210", "P9211"
CURRENT = "01"

# page and row: (section, line, level). Levels mean the same as on page 40.08.
BALANCE_ROWS = {
    "P921001": ("Assets", "Cash and cash equivalents", "component"),
    "P921011": ("Assets", "Accrued investment income", "component"),
    "P921014": ("Assets", "Investments", "component"),
    "P921015": ("Assets", "Equity accounted investees", "component"),
    "P921016": ("Assets", "Derivative assets", "component"),
    "P921017": ("Assets", "Investment properties", "component"),
    "P921018": ("Assets", "Asset for insurance acquisition cash flows", "component"),
    "P921041": ("Assets", "Property and equipment", "component"),
    "P921044": ("Assets", "Deferred tax assets", "component"),
    "P921050": ("Assets", "Assets held for sale", "component"),
    "P921052": ("Assets", "Current tax assets", "component"),
    "P921054": ("Assets", "Goodwill", "component"),
    "P921056": ("Assets", "Intangible assets", "component"),
    "P921058": ("Assets", "Defined benefit pension plan surplus", "component"),
    "P921062": ("Assets", "Insurance contract assets", "component"),
    "P921064": ("Assets", "Reinsurance contract held assets", "component"),
    "P921088": ("Assets", "Other assets", "component"),
    "P921089": ("Assets", "Total assets", "total"),
    "P9211030": ("Liabilities", "Provisions, accruals and other liabilities", "component"),
    "P9211040": ("Liabilities", "Liabilities held for sale", "component"),
    "P9211050": ("Liabilities", "Current tax liabilities", "component"),
    "P9211060": ("Liabilities", "Encumbrances on real estate and mortgage loans", "component"),
    "P9211070": ("Liabilities", "Derivative liabilities", "component"),
    "P9211090": ("Liabilities", "Other debt", "component"),
    "P9211100": ("Liabilities", "Deferred tax liabilities", "component"),
    "P9211110": ("Liabilities", "Defined benefit pension plan deficit", "component"),
    "P9211120": ("Liabilities", "Other employment benefits", "component"),
    "P9211130": ("Liabilities", "Subordinated debt", "component"),
    "P9211140": ("Liabilities", "Preferred shares classed as debt", "component"),
    "P9211169": ("Liabilities", "Insurance contract liabilities", "component"),
    "P9211189": ("Liabilities", "Reinsurance contract held liabilities", "component"),
    "P9211299": ("Liabilities", "Liabilities before policyholders' liabilities", "subtotal"),
    "P9211399": ("Liabilities", "Total liabilities", "total"),
    "P9211410": ("Equity", "Policyholders' residual interest (non-stock)", "component"),
    "P9211499": ("Equity", "Total policyholders' equity", "subtotal"),
    "P9211510": ("Equity", "Common shares issued", "component"),
    "P9211520": ("Equity", "Preferred shares issued", "component"),
    "P9211530": ("Equity", "Contributed surplus", "component"),
    "P9211550": ("Equity", "Retained earnings", "component"),
    "P9211560": ("Equity", "Nuclear and other reserves", "component"),
    "P9211570": ("Equity", "Accumulated other comprehensive income", "component"),
    "P9211599": ("Equity", "Total shareholders' equity", "subtotal"),
    "P9211699": ("Equity", "Total equity", "total"),
    "P9211799": ("Liabilities and equity", "Total liabilities and equity", "total"),
    "P9211999": ("Liabilities and equity", "Total liabilities, equity, head office account, reserves and AOCI", "total"),
}


def _parts(section):
    return [r for r, (s, _, level) in BALANCE_ROWS.items() if s == section and level == "component"]


BALANCE_ROLLUPS = {
    "P921089": _parts("Assets"),
    "P9211299": _parts("Liabilities"),
    "P9211399": ["P9211299"],
    "P9211499": ["P9211410"],
    "P9211599": [r for r in _parts("Equity") if r != "P9211410"],
    "P9211699": ["P9211499", "P9211599"],
    "P9211799": ["P9211399", "P9211699"],
    "P9211999": ["P9211799"],
}

# (quarter, id) where total assets don't equal total liabilities and equity as filed: Suecia Re and Arch in Q1 2023
# (C$6 million and C$3 thousand), Primmum and Security National in Q1 2024, and so OSFI's total in both quarters.
UNBALANCED = {("Q1 - 2023", i) for i in ("27916", "27831", "1000012")} | {("Q1 - 2024", i) for i in ("27839", "27968", "1000012")}


def describe_balance(code: str, osfi_label: str) -> dict:
    """Turn a balance sheet code into its meaning. Raises on a code we don't know."""
    row, col = code[:-2], code[-2:]
    if row not in BALANCE_ROWS or col != CURRENT:
        raise ValueError(f"Unknown balance sheet line: {code} ({osfi_label})")
    section, line, level = BALANCE_ROWS[row]
    return dict(code=code, section=section, line=line, level=level, osfi_label=osfi_label)


# ---- Income statement: page 92.22, plus two totals from page 92.42
# OSFI reports it for the year to date. The loader also works out each quarter alone. Column 01 is the current period, as above.
INCOME = "P9222"

# page and row: (section, line, level, sign). The sign is how the line enters the total it belongs to. A memo line enters none.
INCOME_ROWS = {
    "P9222010": ("Insurance", "Insurance revenue, premium allocation approach (PAA) contracts", "component", 1),
    "P9222020": ("Insurance", "Insurance revenue, general measurement method (GMM) contracts", "component", 1),
    "P9222099": ("Insurance", "Total insurance revenue", "subtotal", 1),
    "P9222110": ("Insurance", "Insurance service expenses", "component", -1),
    "P9222120": ("Insurance", "Net expenses from reinsurance contracts held", "component", 1),
    "P9222199": ("Insurance", "Insurance service result", "subtotal", 1),
    "P9222220": ("Investment", "Interest revenue on financial assets", "component", 1),
    "P9222230": ("Investment", "Net investment income other than interest revenue", "component", 1),
    "P9222250": ("Investment", "Provision for credit losses", "component", -1),
    "P9222300": ("Investment", "Investment return", "subtotal", 1),
    "P9222310": ("Investment", "Net finance income (expenses) from insurance contracts", "component", 1),
    "P9222315": ("Investment", "Net finance income (expenses) from segregated funds", "component", 1),
    "P9222320": ("Investment", "Net finance income (expenses) from reinsurance contracts held", "component", 1),
    "P9222399": ("Investment", "Net investment result", "subtotal", 1),
    "P9222410": ("Other", "Other income", "component", 1),
    "P9222415": ("Other", "Share of net income (loss) of equity accounted investees", "component", 1),
    "P9222420": ("Other", "General and operating expenses", "component", -1),
    "P9222430": ("Other", "Other income and expenses", "subtotal", 1),
    "P9222440": ("Profit", "Profit (loss) before taxes", "subtotal", 1),
    "P9222450": ("Profit", "Current taxes", "component", 1),
    "P9222460": ("Profit", "Deferred taxes", "component", 1),
    "P9222499": ("Profit", "Total income taxes", "subtotal", -1),
    "P9222510": ("Profit", "Profit (loss) after taxes", "subtotal", 1),
    "P9222520": ("Profit", "Discontinued operations, net of taxes", "component", 1),
    "P9222630": ("Profit", "Net income attributable to residual interest policyholders", "memo", 0),
    "P9222650": ("Profit", "Net income attributable to equity holders", "memo", 0),
    "P9222999": ("Profit", "Net income (loss)", "total", 1),
    "P924221": ("Comprehensive income", "Total other comprehensive income (loss)", "component", 1),
    "P924239": ("Comprehensive income", "Total comprehensive income (loss)", "total", 1),
}

INCOME_ROLLUPS = {
    "P9222099": ["P9222010", "P9222020"],
    "P9222199": ["P9222099", "P9222110", "P9222120"],
    "P9222300": ["P9222220", "P9222230", "P9222250"],
    "P9222399": ["P9222300", "P9222310", "P9222315", "P9222320"],
    "P9222430": ["P9222410", "P9222415", "P9222420"],
    "P9222440": ["P9222199", "P9222399", "P9222430"],
    "P9222499": ["P9222450", "P9222460"],
    "P9222510": ["P9222440", "P9222499"],
    "P9222999": ["P9222510", "P9222520"],
    "P924239": ["P9222999", "P924221"],
}


def describe_income(code: str, osfi_label: str) -> dict:
    """Turn an income statement code into its meaning. Raises on a code we don't know."""
    row, col = code[:-2], code[-2:]
    if row not in INCOME_ROWS or col != CURRENT:
        raise ValueError(f"Unknown income statement line: {code} ({osfi_label})")
    section, line, level, sign = INCOME_ROWS[row]
    effect = {1: "added", -1: "subtracted", 0: "not in any total"}[sign]
    return dict(code=code, section=section, line=line, level=level, effect=effect, osfi_label=osfi_label)


# ---- Ratios worked out by this project. None of them is published by OSFI.
# The first seven follow Insurance Bureau of Canada, "IFRS 17 Metrics Discussion Paper", June 2025, page 9. IBC doesn't propose a yield or a
# return on equity. Those two divide by an average balance, as Generali and Zurich do for investments.
IBC_PAPER = "https://a.storyblok.com/f/286005117235877/5dff6ca85d/ifrs17-metrics-discussion-paper-2025.pdf"
REVENUE = "P9222099"
INVESTED = ["P921001", "P921014", "P921017"]      # cash, investments and investment properties. Income from affiliates is on another line.
AFFILIATES, EQUITY = "P921015", "P9211699"
_GROSS, _REINSURANCE = {"P9222110": 1}, {"P9222120": -1}
_GENERAL, _FINANCE = {"P9222420": 1}, {"P9222310": -1, "P9222320": -1}

# name: (what is divided, as {row: sign}, what it is divided by, formula in words, source)
RATIOS = {
    "Gross insurance service ratio": (_GROSS, "revenue", "Insurance service expenses / total insurance revenue", "IBC"),
    "Reinsurance impact ratio": (_REINSURANCE, "revenue", "Net expenses from reinsurance contracts held / total insurance revenue", "IBC"),
    "Net insurance service ratio": (_GROSS | _REINSURANCE, "revenue", "Gross insurance service ratio + reinsurance impact ratio", "IBC"),
    "General and operating expense ratio": (_GENERAL, "revenue", "General and operating expenses / total insurance revenue", "IBC"),
    "Operating combined ratio": (_GROSS | _REINSURANCE | _GENERAL, "revenue",
                                 "Net insurance service ratio + general and operating expense ratio", "IBC"),
    "Net insurance finance expense ratio": (_FINANCE, "revenue",
                                            "Net finance expenses from insurance and reinsurance contracts / total insurance revenue", "IBC"),
    "Comprehensive combined ratio": (_GROSS | _REINSURANCE | _GENERAL | _FINANCE, "revenue",
                                     "Operating combined ratio + net insurance finance expense ratio", "IBC"),
    "Investment yield": ({"P9222300": 1}, "invested", "Investment return / average cash, investments and investment properties", "This project"),
    "Return on equity": ({"P9222999": 1}, "equity", "Net income / average total equity", "This project"),
}
PERIODS = {"quarter": "That quarter alone", "year to date": "Start of the fiscal year to the end of that quarter",
           "last four quarters": "The four quarters ending with that one"}
