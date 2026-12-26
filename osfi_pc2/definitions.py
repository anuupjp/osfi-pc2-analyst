"""Write DEFINITIONS.md, a readable version of the dictionary.

    python -m osfi_pc2.definitions

It is built from dictionary.py and the loaded data, so edit those and run this again rather than editing the page.
"""
from .config import ROOT
from .dictionary import BALANCE_ROLLUPS, BALANCE_ROWS, COLUMNS, IBC_PAPER, INCOME_ROLLUPS, INCOME_ROWS, RATIOS, ROLLUPS, ROWS

PAGE_PATH = ROOT / "DEFINITIONS.md"
INSTRUCTIONS = ("https://www.osfi-bsif.gc.ca/en/data-forms/reporting-returns/filing-financial-returns/"
                "financial-reporting-instructions/pc-insurance-return-section-iv-detailed-instructions")
COLUMN_NOTES = {
    "05": "Investments classified as held for trading.",
    "15": "Derivatives in designated hedges, plus the hedged item for fair value hedges.",
    "20": "No figure has been reported in this column in these quarters.",
    "25": "Has figures only from Q1 2023 to Q4 2024.",
    "30": "Includes investment properties valued at cost.",
    "35": "The app uses this column when a question doesn't name an accounting category.",
}
# Rows OSFI's instructions explain, in our words
ROW_NOTES = [
    ("010", "Original term of one year or less, such as term deposits, GICs, commercial paper and treasury bills. Excludes cash equivalents."),
    ("110 to 199", "Bonds with a fixed maturity, including convertible bonds, stripped bonds, asset-backed securities and GICs longer than one year."),
    ("110 to 130", "Government covers securities issued or guaranteed by OECD central governments and by Canadian provinces and territories. "
                   "So the federal rows may include other countries' government bonds, not only Canada's."),
    ("160, 170", "Public: registered and traded to the public."),
    ("180, 190", "Private: not traded to the public, and usually offered to one investor or a small group."),
    ("160, 180", "Investment grade means rated BBB or higher, or judged to be at that level for private bonds."),
    ("210", "After provisions for loans that may not be collected."),
    ("259", "Includes convertible preferred shares."),
    ("279", "Includes options, warrants and rights on common shares."),
    ("310, 320", "Includes leases, seed money for segregated funds and other financial assets not listed elsewhere."),
    ("510", "Investments issued outside Canada."),
    ("520", "Issued by Canadian companies or governments, but in a foreign currency."),
]
# Balance sheet lines OSFI's instructions explain, in our words
BALANCE_NOTES = {
    "P921014": "Each insurer on its own, so it can differ from the page 40.08 total.",
    "P921015": "Stakes in subsidiaries, associates and joint ventures, and pooled funds shared between affiliated companies.",
    "P921017": "Includes leased properties that count as investment property.",
    "P921041": "Includes leased property and equipment.",
    "P921050": "Assets in groups being sold.",
    "P921058": "Pension plans in surplus.",
    "P921088": "Includes prepaid expenses, receivables and deferred charges not tied to insurance contracts.",
    "P9211030": "Includes lease liabilities and payables not tied to insurance contracts.",
    "P9211040": "Liabilities in groups being sold. Current figures only in Q4 2025.",
    "P9211110": "Pension plans in deficit.",
    "P9211410": "Mainly mutual insurers, where policyholders rather than shareholders own what is left over.",
    "P9211550": "Stock companies only.",
    "P9211699": "The app uses this line when a question just says equity. It isn't regulatory capital.",
}


def _balance_section():
    out = """
## Balance sheet, pages 92.10 and 92.11

Canadian insurers only. These codes have a page, a row and a two-digit column: `P92101401` is page 92.10, row `14`, column `01`, which is
investments at the end of the quarter. Column `03` repeats the previous year-end, often restated, and isn't loaded.

Each insurer is shown on its own. Subsidiaries aren't consolidated, so a parent's stake in them is on the equity accounted investees line.

| Code | Section | Line | Type | Note |
| --- | --- | --- | --- | --- |
"""
    for row, (section, line, level) in BALANCE_ROWS.items():
        out += f"| `{row}01` | {section} | {line} | {level.capitalize()} | {BALANCE_NOTES.get(row, '')} |\n"
    out += f"""
The notes are in our words, from [OSFI's instructions]({INSTRUCTIONS}) for pages 20.10, 20.11 and 40.84, which also cover these pages,
or from the data. Read on 2026-12-25.

The load checks that every total equals its parts for each company and quarter, that total assets equal total liabilities and equity, and that
OSFI's Canadian total is the sum of the companies. The [filings that don't balance](README.md#known-issues-in-the-data) are listed in the README.

| Total | Equals the sum of |
| --- | --- |
"""
    for parent, kids in BALANCE_ROLLUPS.items():
        what = f"all {len(kids)} lines above it in its section" if len(kids) > 6 else ", ".join(f"`{k}01`" for k in kids)
        out += f"| `{parent}01` {BALANCE_ROWS[parent][1]} | {what} |\n"
    return out


# Income statement lines OSFI's instructions explain, in our words
INCOME_NOTES = {
    "P9222010": "Contracts measured with the simpler method, mostly those of a year or less.",
    "P9222120": "What the insurer pays for reinsurance less what it recovers. Negative is a cost.",
    "P9222220": "Interest on cash, bonds, mortgage loans and other interest-bearing investments.",
    "P9222230": "Realized and fair value gains, dividends and rental income, less related expenses. OSFI's label is \"Net investment income excluding segregated funds\".",
    "P9222250": "Impairment losses. Positive is a cost.",
    "P9222300": "Interest revenue plus other net investment income, less credit losses. The app gives this first for investment income.",
    "P9222310": "The effect of time and interest rates on insurance contract balances. Usually negative.",
    "P9222415": "The insurer's share of profits in subsidiaries, associates, joint ventures and pooled funds.",
    "P9222999": "The app uses this line for net income or profit.",
}


def _income_section():
    out = """
## Income statement, pages 92.22 and 92.42

Canadian insurers only, each on its own as on the balance sheet. OSFI's figures are for the **year to date**: Q3 covers the first three quarters.
The app keeps two amounts for each line:

- **Year to date:** OSFI's figure.
- **Quarter only:** worked out by this project as the year to date less the quarter before. A line left blank in the quarter before counts as nil,
  which is how OSFI's totals treat it. If the insurer didn't file for the quarter before, there is no quarter-only figure.

The effect says how a line enters the total it belongs to. Expenses marked subtracted are positive numbers.

| Code | Section | Line | Type | Effect | Note |
| --- | --- | --- | --- | --- | --- |
"""
    for row, (section, line, level, sign) in INCOME_ROWS.items():
        effect = {1: "Added", -1: "Subtracted", 0: "Not in any total"}[sign]
        out += f"| `{row}01` | {section} | {line} | {level.capitalize()} | {effect} | {INCOME_NOTES.get(row, '')} |\n"
    out += f"""
The notes are in our words, partly from [OSFI's instructions]({INSTRUCTIONS}) for page 20.22, which also cover page 92.22. Read on 2026-12-25.
From page 92.42 the app loads only the two totals. The detailed other comprehensive income lines aren't loaded.

The load checks every total below for each company and quarter, and that OSFI's Canadian total is the sum of the companies.

| Total | Equals |
| --- | --- |
"""
    for parent, kids in INCOME_ROLLUPS.items():
        parts = " ".join(("- " if INCOME_ROWS[k][3] < 0 else "+ ") + f"`{k}01`" for k in kids).removeprefix("+ ")
        out += f"| `{parent}01` {INCOME_ROWS[parent][1]} | {parts} |\n"
    return out


def _ratio_section():
    out = f"""
## Ratios

**Worked out by this project, not published by OSFI.** Canadian insurers and OSFI's Canadian total only. The insurance ratios follow the
[IFRS 17 Metrics Discussion Paper]({IBC_PAPER}) by Insurance Bureau of Canada (IBC), June 2025, page 9. IBC offers them as preliminary, not as a standard,
and doesn't propose a yield or a return on equity. Those two divide by an average balance, as insurers such as Generali and Zurich do for investments.

| Ratio | Formula | Source |
| --- | --- | --- |
"""
    for name, (_, _, words, source) in RATIOS.items():
        out += f"| {name} | {words} | {source} |\n"
    out += """
- **Reading them:** for the insurance ratios, below 100% is a profit on that measure and above 100% is a loss.
- **Periods:** each quarter alone, the year to date, and the last four quarters. Yield and return on equity cover the last four quarters only and use
  the average of five quarter-end balances.
- **Not the same as insurers' published combined ratios.** Many insurers use claims before discounting, or revenue after reinsurance premiums. The pages
  loaded here don't show either.
- **Investment yield** includes market gains and losses. It leaves out stakes in affiliates and the income from them, which OSFI shows on separate lines.
- **Return on equity** for the industry is a rough guide, because subsidiaries can be counted twice.

The app marks a ratio with a caution when:

- the filing errors in Q1 2024 affect it
- stakes in affiliates are more than 25% of the insurer's cash, investments and affiliates, so the yield would mislead
- revenue in the period is under C$1 million, or the ratio is above 200% or below -200%

The load checks that 100% less the net insurance service ratio is OSFI's insurance service result as a share of revenue, for every filing.
"""
    return out


def _row_name(row):
    asset_class, detail, _, level = ROWS[row]
    if level != "component":
        return detail
    return f"{asset_class}: {detail}" if detail else asset_class


def build(con) -> str:
    codes = [r[0] for r in con.execute("SELECT code FROM line_items ORDER BY code").fetchall()]
    used = {row: [c[8:] for c in codes if c[5:8] == row] for row in ROWS}
    out = f"""# What the codes mean

OSFI's file identifies every figure by a code, such as `P400811005`. This page explains the {len(codes)} codes on page 40.08 of return PC2,
Summary of investments, that have figures between Q1 2023 and Q3 2026. The [balance sheet](#balance-sheet-pages-9210-and-9211) and
[income statement](#income-statement-pages-9222-and-9242) codes follow, then the
[ratios](#ratios) this project works out from them.

**These are this project's reading of OSFI's codes and labels, not official OSFI wording.** For official definitions, see
[OSFI's P&C return instructions]({INSTRUCTIONS}), under page 40.08.

All values are in thousands of Canadian dollars, as at the end of the quarter.

## How to read a code

`P400811005` has three parts:

| Part | Digits | Meaning |
| --- | --- | --- |
| Page | `P4008` | Page 40.08, Summary of investments |
| Row | `110` | Federal government bonds, investment grade |
| Column | `05` | Fair value through profit or loss |

So it is the amount of investment grade federal government bonds held at fair value through profit or loss.

## Rows: what is held

The type tells you what can be added together:

- **Component:** a single line that adds up into a subtotal or the total.
- **Subtotal** and **total:** already include their components, so never add them to those lines.
- **Memo:** a second view of holdings already counted in the lines above. Never add it to them.

| Row | Line | Credit grade | Type | Columns with figures |
| --- | --- | --- | --- | --- |
"""
    for row, (_, _, grade, level) in ROWS.items():
        out += f"| `{row}` | {_row_name(row)} | {grade or ''} | {level.capitalize()} | {', '.join(used[row])} |\n"
    out += f"""
### What OSFI's instructions add

In our words, from the [instructions for page 40.08]({INSTRUCTIONS}), read on 2026-12-24. Rows not listed have no explanation there.

| Rows | What they cover |
| --- | --- |
"""
    for rows, note in ROW_NOTES:
        out += f"| {rows} | {note} |\n"
    out += """
## Columns: how it is measured

Columns `05` to `30` add up to column `35`. Columns `60` and `65` are extra information and aren't part of that sum.

| Column | Meaning | Note |
| --- | --- | --- |
"""
    for col, (_, meaning) in COLUMNS.items():
        out += f"| `{col}` | {meaning} | {COLUMN_NOTES.get(col, '')} |\n"
    out += """
## How the lines add up

The load checks these on the balance sheet value for every company and quarter, and stops if one is off by more than C$2 thousand.

| Row | Equals the sum of rows |
| --- | --- |
"""
    for parent, kids in ROLLUPS.items():
        out += f"| `{parent}` {_row_name(parent)} | {', '.join(f'`{k}`' for k in kids)} |\n"
    out += """
## Where OSFI's label and the code disagree

From Q4 2024, OSFI's labels for row `110`, federal government bonds, say "Below Investment Grade" on some columns. The same codes were labelled
"Investment Grade" before that, and row `115` is the below investment grade row. The app goes by the code and keeps OSFI's label beside it.

""" + _balance_section() + _income_section() + _ratio_section() + """
## The two industry totals

| Id | Meaning |
| --- | --- |
| `1000012` | OSFI's total for Canadian P&C insurers |
| `1000013` | OSFI's total for foreign P&C insurers |

Use these for industry figures. On page 40.08, adding up the Canadian companies gives more than OSFI's total. The balance sheet and income
statement cover only `1000012`, and there OSFI's total is exactly the sum of the companies. See
[known issues in the data](README.md#known-issues-in-the-data) for this and other traps.

---

Generated from `osfi_pc2/dictionary.py` by `python -m osfi_pc2.definitions`.
"""
    return out


def main():
    from .query import connect
    con = connect()
    try:
        PAGE_PATH.write_text(build(con), "utf-8", newline="\n")
    finally:
        con.close()
    print(f"Wrote {PAGE_PATH.name}")


if __name__ == "__main__":
    main()
