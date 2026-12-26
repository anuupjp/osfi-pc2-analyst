# What the codes mean

OSFI's file identifies every figure by a code, such as `P400811005`. This page explains the 121 codes on page 40.08 of return PC2,
Summary of investments, that have figures between Q1 2023 and Q3 2026. The [balance sheet](#balance-sheet-pages-9210-and-9211) and
[income statement](#income-statement-pages-9222-and-9242) codes follow, then the
[ratios](#ratios) this project works out from them.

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


## Balance sheet, pages 92.10 and 92.11

Canadian insurers only. These codes have a page, a row and a two-digit column: `P92101401` is page 92.10, row `14`, column `01`, which is
investments at the end of the quarter. Column `03` repeats the previous year-end, often restated, and isn't loaded.

Each insurer is shown on its own. Subsidiaries aren't consolidated, so a parent's stake in them is on the equity accounted investees line.

| Code | Section | Line | Type | Note |
| --- | --- | --- | --- | --- |
| `P92100101` | Assets | Cash and cash equivalents | Component |  |
| `P92101101` | Assets | Accrued investment income | Component |  |
| `P92101401` | Assets | Investments | Component | Each insurer on its own, so it can differ from the page 40.08 total. |
| `P92101501` | Assets | Equity accounted investees | Component | Stakes in subsidiaries, associates and joint ventures, and pooled funds shared between affiliated companies. |
| `P92101601` | Assets | Derivative assets | Component |  |
| `P92101701` | Assets | Investment properties | Component | Includes leased properties that count as investment property. |
| `P92101801` | Assets | Asset for insurance acquisition cash flows | Component |  |
| `P92104101` | Assets | Property and equipment | Component | Includes leased property and equipment. |
| `P92104401` | Assets | Deferred tax assets | Component |  |
| `P92105001` | Assets | Assets held for sale | Component | Assets in groups being sold. |
| `P92105201` | Assets | Current tax assets | Component |  |
| `P92105401` | Assets | Goodwill | Component |  |
| `P92105601` | Assets | Intangible assets | Component |  |
| `P92105801` | Assets | Defined benefit pension plan surplus | Component | Pension plans in surplus. |
| `P92106201` | Assets | Insurance contract assets | Component |  |
| `P92106401` | Assets | Reinsurance contract held assets | Component |  |
| `P92108801` | Assets | Other assets | Component | Includes prepaid expenses, receivables and deferred charges not tied to insurance contracts. |
| `P92108901` | Assets | Total assets | Total |  |
| `P921103001` | Liabilities | Provisions, accruals and other liabilities | Component | Includes lease liabilities and payables not tied to insurance contracts. |
| `P921104001` | Liabilities | Liabilities held for sale | Component | Liabilities in groups being sold. Current figures only in Q4 2025. |
| `P921105001` | Liabilities | Current tax liabilities | Component |  |
| `P921106001` | Liabilities | Encumbrances on real estate and mortgage loans | Component |  |
| `P921107001` | Liabilities | Derivative liabilities | Component |  |
| `P921109001` | Liabilities | Other debt | Component |  |
| `P921110001` | Liabilities | Deferred tax liabilities | Component |  |
| `P921111001` | Liabilities | Defined benefit pension plan deficit | Component | Pension plans in deficit. |
| `P921112001` | Liabilities | Other employment benefits | Component |  |
| `P921113001` | Liabilities | Subordinated debt | Component |  |
| `P921114001` | Liabilities | Preferred shares classed as debt | Component |  |
| `P921116901` | Liabilities | Insurance contract liabilities | Component |  |
| `P921118901` | Liabilities | Reinsurance contract held liabilities | Component |  |
| `P921129901` | Liabilities | Liabilities before policyholders' liabilities | Subtotal |  |
| `P921139901` | Liabilities | Total liabilities | Total |  |
| `P921141001` | Equity | Policyholders' residual interest (non-stock) | Component | Mainly mutual insurers, where policyholders rather than shareholders own what is left over. |
| `P921149901` | Equity | Total policyholders' equity | Subtotal |  |
| `P921151001` | Equity | Common shares issued | Component |  |
| `P921152001` | Equity | Preferred shares issued | Component |  |
| `P921153001` | Equity | Contributed surplus | Component |  |
| `P921155001` | Equity | Retained earnings | Component | Stock companies only. |
| `P921156001` | Equity | Nuclear and other reserves | Component |  |
| `P921157001` | Equity | Accumulated other comprehensive income | Component |  |
| `P921159901` | Equity | Total shareholders' equity | Subtotal |  |
| `P921169901` | Equity | Total equity | Total | The app uses this line when a question just says equity. It isn't regulatory capital. |
| `P921179901` | Liabilities and equity | Total liabilities and equity | Total |  |
| `P921199901` | Liabilities and equity | Total liabilities, equity, head office account, reserves and AOCI | Total |  |

The notes are in our words, from [OSFI's instructions](https://www.osfi-bsif.gc.ca/en/data-forms/reporting-returns/filing-financial-returns/financial-reporting-instructions/pc-insurance-return-section-iv-detailed-instructions) for pages 20.10, 20.11 and 40.84, which also cover these pages,
or from the data. Read on 2026-12-25.

The load checks that every total equals its parts for each company and quarter, that total assets equal total liabilities and equity, and that
OSFI's Canadian total is the sum of the companies. The [filings that don't balance](README.md#known-issues-in-the-data) are listed in the README.

| Total | Equals the sum of |
| --- | --- |
| `P92108901` Total assets | all 17 lines above it in its section |
| `P921129901` Liabilities before policyholders' liabilities | all 13 lines above it in its section |
| `P921139901` Total liabilities | `P921129901` |
| `P921149901` Total policyholders' equity | `P921141001` |
| `P921159901` Total shareholders' equity | `P921151001`, `P921152001`, `P921153001`, `P921155001`, `P921156001`, `P921157001` |
| `P921169901` Total equity | `P921149901`, `P921159901` |
| `P921179901` Total liabilities and equity | `P921139901`, `P921169901` |
| `P921199901` Total liabilities, equity, head office account, reserves and AOCI | `P921179901` |

## Income statement, pages 92.22 and 92.42

Canadian insurers only, each on its own as on the balance sheet. OSFI's figures are for the **year to date**: Q3 covers the first three quarters.
The app keeps two amounts for each line:

- **Year to date:** OSFI's figure.
- **Quarter only:** worked out by this project as the year to date less the quarter before. A line left blank in the quarter before counts as nil,
  which is how OSFI's totals treat it. If the insurer didn't file for the quarter before, there is no quarter-only figure.

The effect says how a line enters the total it belongs to. Expenses marked subtracted are positive numbers.

| Code | Section | Line | Type | Effect | Note |
| --- | --- | --- | --- | --- | --- |
| `P922201001` | Insurance | Insurance revenue, premium allocation approach (PAA) contracts | Component | Added | Contracts measured with the simpler method, mostly those of a year or less. |
| `P922202001` | Insurance | Insurance revenue, general measurement method (GMM) contracts | Component | Added |  |
| `P922209901` | Insurance | Total insurance revenue | Subtotal | Added |  |
| `P922211001` | Insurance | Insurance service expenses | Component | Subtracted |  |
| `P922212001` | Insurance | Net expenses from reinsurance contracts held | Component | Added | What the insurer pays for reinsurance less what it recovers. Negative is a cost. |
| `P922219901` | Insurance | Insurance service result | Subtotal | Added |  |
| `P922222001` | Investment | Interest revenue on financial assets | Component | Added | Interest on cash, bonds, mortgage loans and other interest-bearing investments. |
| `P922223001` | Investment | Net investment income other than interest revenue | Component | Added | Realized and fair value gains, dividends and rental income, less related expenses. OSFI's label is "Net investment income excluding segregated funds". |
| `P922225001` | Investment | Provision for credit losses | Component | Subtracted | Impairment losses. Positive is a cost. |
| `P922230001` | Investment | Investment return | Subtotal | Added | Interest revenue plus other net investment income, less credit losses. The app gives this first for investment income. |
| `P922231001` | Investment | Net finance income (expenses) from insurance contracts | Component | Added | The effect of time and interest rates on insurance contract balances. Usually negative. |
| `P922231501` | Investment | Net finance income (expenses) from segregated funds | Component | Added |  |
| `P922232001` | Investment | Net finance income (expenses) from reinsurance contracts held | Component | Added |  |
| `P922239901` | Investment | Net investment result | Subtotal | Added |  |
| `P922241001` | Other | Other income | Component | Added |  |
| `P922241501` | Other | Share of net income (loss) of equity accounted investees | Component | Added | The insurer's share of profits in subsidiaries, associates, joint ventures and pooled funds. |
| `P922242001` | Other | General and operating expenses | Component | Subtracted |  |
| `P922243001` | Other | Other income and expenses | Subtotal | Added |  |
| `P922244001` | Profit | Profit (loss) before taxes | Subtotal | Added |  |
| `P922245001` | Profit | Current taxes | Component | Added |  |
| `P922246001` | Profit | Deferred taxes | Component | Added |  |
| `P922249901` | Profit | Total income taxes | Subtotal | Subtracted |  |
| `P922251001` | Profit | Profit (loss) after taxes | Subtotal | Added |  |
| `P922252001` | Profit | Discontinued operations, net of taxes | Component | Added |  |
| `P922263001` | Profit | Net income attributable to residual interest policyholders | Memo | Not in any total |  |
| `P922265001` | Profit | Net income attributable to equity holders | Memo | Not in any total |  |
| `P922299901` | Profit | Net income (loss) | Total | Added | The app uses this line for net income or profit. |
| `P92422101` | Comprehensive income | Total other comprehensive income (loss) | Component | Added |  |
| `P92423901` | Comprehensive income | Total comprehensive income (loss) | Total | Added |  |

The notes are in our words, partly from [OSFI's instructions](https://www.osfi-bsif.gc.ca/en/data-forms/reporting-returns/filing-financial-returns/financial-reporting-instructions/pc-insurance-return-section-iv-detailed-instructions) for page 20.22, which also cover page 92.22. Read on 2026-12-25.
From page 92.42 the app loads only the two totals. The detailed other comprehensive income lines aren't loaded.

The load checks every total below for each company and quarter, and that OSFI's Canadian total is the sum of the companies.

| Total | Equals |
| --- | --- |
| `P922209901` Total insurance revenue | `P922201001` + `P922202001` |
| `P922219901` Insurance service result | `P922209901` - `P922211001` + `P922212001` |
| `P922230001` Investment return | `P922222001` + `P922223001` - `P922225001` |
| `P922239901` Net investment result | `P922230001` + `P922231001` + `P922231501` + `P922232001` |
| `P922243001` Other income and expenses | `P922241001` + `P922241501` - `P922242001` |
| `P922244001` Profit (loss) before taxes | `P922219901` + `P922239901` + `P922243001` |
| `P922249901` Total income taxes | `P922245001` + `P922246001` |
| `P922251001` Profit (loss) after taxes | `P922244001` - `P922249901` |
| `P922299901` Net income (loss) | `P922251001` + `P922252001` |
| `P92423901` Total comprehensive income (loss) | `P922299901` + `P92422101` |

## Ratios

**Worked out by this project, not published by OSFI.** Canadian insurers and OSFI's Canadian total only. The insurance ratios follow the
[IFRS 17 Metrics Discussion Paper](https://a.storyblok.com/f/286005117235877/5dff6ca85d/ifrs17-metrics-discussion-paper-2025.pdf) by Insurance Bureau of Canada (IBC), June 2025, page 9. IBC offers them as preliminary, not as a standard,
and doesn't propose a yield or a return on equity. Those two divide by an average balance, as insurers such as Generali and Zurich do for investments.

| Ratio | Formula | Source |
| --- | --- | --- |
| Gross insurance service ratio | Insurance service expenses / total insurance revenue | IBC |
| Reinsurance impact ratio | Net expenses from reinsurance contracts held / total insurance revenue | IBC |
| Net insurance service ratio | Gross insurance service ratio + reinsurance impact ratio | IBC |
| General and operating expense ratio | General and operating expenses / total insurance revenue | IBC |
| Operating combined ratio | Net insurance service ratio + general and operating expense ratio | IBC |
| Net insurance finance expense ratio | Net finance expenses from insurance and reinsurance contracts / total insurance revenue | IBC |
| Comprehensive combined ratio | Operating combined ratio + net insurance finance expense ratio | IBC |
| Investment yield | Investment return / average cash, investments and investment properties | This project |
| Return on equity | Net income / average total equity | This project |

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
