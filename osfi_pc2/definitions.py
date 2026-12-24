"""Write DEFINITIONS.md, a readable version of the page 40.08 dictionary.

    python -m osfi_pc2.definitions

It is built from dictionary.py and the loaded data, so edit those and run this again rather than editing the page.
"""
from .config import ROOT
from .dictionary import COLUMNS, ROLLUPS, ROWS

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
Summary of investments, that have figures between Q1 2023 and Q3 2026.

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
    return out + """
## Where OSFI's label and the code disagree

From Q4 2024, OSFI's labels for row `110`, federal government bonds, say "Below Investment Grade" on some columns. The same codes were labelled
"Investment Grade" before that, and row `115` is the below investment grade row. The app goes by the code and keeps OSFI's label beside it.

## The two industry totals

| Id | Meaning |
| --- | --- |
| `1000012` | OSFI's total for Canadian P&C insurers |
| `1000013` | OSFI's total for foreign P&C insurers |

Use these for industry figures. Adding up the Canadian companies gives more than OSFI's total. See
[known issues in the data](README.md#known-issues-in-the-data) for this and other traps.

---

Generated from `osfi_pc2/dictionary.py` by `python -m osfi_pc2.definitions`.
"""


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
