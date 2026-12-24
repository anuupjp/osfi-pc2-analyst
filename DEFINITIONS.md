# What the codes mean

OSFI's file identifies every figure by a code, such as `P400811005`. This page explains the 121 codes on page 40.08 of return PC2,
Summary of investments, that have figures between Q1 2023 and Q3 2026.

**These are this project's reading of OSFI's codes and labels, not official OSFI wording.** For official definitions, see
[OSFI's P&C return instructions](https://www.osfi-bsif.gc.ca/en/data-forms/reporting-returns/filing-financial-returns/financial-reporting-instructions/pc-insurance-return-section-iv-detailed-instructions), under page 40.08.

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
| `010` | Short term investments |  | Component | 05, 10, 15, 25, 30, 35, 65 |
| `110` | Bonds: Government - Federal | Investment grade | Component | 05, 10, 15, 25, 30, 35, 65 |
| `115` | Bonds: Government - Federal | Below investment grade | Component | 05, 10, 35 |
| `120` | Bonds: Government - Provincial | Investment grade | Component | 05, 10, 15, 25, 30, 35, 65 |
| `130` | Bonds: Government - Provincial | Below investment grade | Component | 05, 10, 25, 35 |
| `140` | Bonds: Municipal, public authority, schools | Investment grade | Component | 05, 10, 25, 30, 35, 65 |
| `150` | Bonds: Municipal, public authority, schools | Below investment grade | Component | 05, 10, 35 |
| `160` | Bonds: Corporate - Public | Investment grade | Component | 05, 10, 15, 25, 30, 35, 60, 65 |
| `170` | Bonds: Corporate - Public | Below investment grade | Component | 05, 10, 25, 35, 65 |
| `180` | Bonds: Corporate - Private | Investment grade | Component | 05, 10, 15, 35 |
| `190` | Bonds: Corporate - Private | Below investment grade | Component | 05, 10, 25, 30, 35 |
| `199` | Total bonds and debentures |  | Subtotal | 05, 10, 15, 25, 30, 35, 60, 65 |
| `210` | Mortgage loans |  | Component | 05, 25, 30, 35, 65 |
| `220` | Preferred shares: Fixed term |  | Component | 05, 10, 25, 35 |
| `230` | Preferred shares: Equity preferred |  | Component | 05, 10, 25, 35, 65 |
| `259` | Total preferred shares |  | Subtotal | 05, 10, 25, 35, 65 |
| `279` | Total common shares |  | Subtotal | 05, 10, 25, 35, 65 |
| `299` | Total shares (preferred + common) |  | Subtotal | 05, 10, 25, 35, 65 |
| `310` | Other loans |  | Component | 05, 25, 30, 35, 60, 65 |
| `320` | Other invested assets |  | Component | 05, 25, 30, 35, 65 |
| `510` | Out of Canada |  | Memo | 35 |
| `520` | Foreign pay securities |  | Memo | 35 |
| `610` | Largest exposure to an entity or connected group |  | Memo | 35 |
| `620` | 2nd largest exposure to an entity or connected group |  | Memo | 35 |
| `630` | Largest pooled holding |  | Memo | 35 |
| `640` | 2nd largest pooled holding |  | Memo | 35 |
| `899` | Total investments |  | Total | 05, 10, 15, 25, 30, 35, 60, 65 |

### What OSFI's instructions add

In our words, from the [instructions for page 40.08](https://www.osfi-bsif.gc.ca/en/data-forms/reporting-returns/filing-financial-returns/financial-reporting-instructions/pc-insurance-return-section-iv-detailed-instructions), read on 2026-12-24. Rows not listed have no explanation there.

| Rows | What they cover |
| --- | --- |
| 010 | Original term of one year or less, such as term deposits, GICs, commercial paper and treasury bills. Excludes cash equivalents. |
| 110 to 199 | Bonds with a fixed maturity, including convertible bonds, stripped bonds, asset-backed securities and GICs longer than one year. |
| 110 to 130 | Government covers securities issued or guaranteed by OECD central governments and by Canadian provinces and territories. So the federal rows may include other countries' government bonds, not only Canada's. |
| 160, 170 | Public: registered and traded to the public. |
| 180, 190 | Private: not traded to the public, and usually offered to one investor or a small group. |
| 160, 180 | Investment grade means rated BBB or higher, or judged to be at that level for private bonds. |
| 210 | After provisions for loans that may not be collected. |
| 259 | Includes convertible preferred shares. |
| 279 | Includes options, warrants and rights on common shares. |
| 310, 320 | Includes leases, seed money for segregated funds and other financial assets not listed elsewhere. |
| 510 | Investments issued outside Canada. |
| 520 | Issued by Canadian companies or governments, but in a foreign currency. |

## Columns: how it is measured

Columns `05` to `30` add up to column `35`. Columns `60` and `65` are extra information and aren't part of that sum.

| Column | Meaning | Note |
| --- | --- | --- |
| `05` | Fair value through profit or loss | Investments classified as held for trading. |
| `10` | Fair value through other comprehensive income |  |
| `15` | Hedges | Derivatives in designated hedges, plus the hedged item for fair value hedges. |
| `20` | Hedged items in cash flow hedges | No figure has been reported in this column in these quarters. |
| `25` | Fair value option, or investment properties at fair value | Has figures only from Q1 2023 to Q4 2024. |
| `30` | Amortized cost | Includes investment properties valued at cost. |
| `35` | Total balance sheet value, columns 05+10+15+20+25+30 | The app uses this column when a question doesn't name an accounting category. |
| `60` | Impaired amount before provisions |  |
| `65` | Market value of the amortized cost column |  |

## How the lines add up

The load checks these on the balance sheet value for every company and quarter, and stops if one is off by more than C$2 thousand.

| Row | Equals the sum of rows |
| --- | --- |
| `199` Total bonds and debentures | `110`, `115`, `120`, `130`, `140`, `150`, `160`, `170`, `180`, `190` |
| `259` Total preferred shares | `220`, `230` |
| `299` Total shares (preferred + common) | `259`, `279` |
| `899` Total investments | `010`, `199`, `210`, `299`, `310`, `320` |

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
