# OSFI PC2 Analyst (unofficial)

**How much do Canada's P&C insurers have invested?** Add up every Canadian company in OSFI's public file for Q3 2026 and you get C$93.7 billion.
OSFI's own total is C$82.6 billion. The obvious answer is C$11 billion too high, probably because parents and subsidiaries report the same assets.

This app answers plain-English questions about insurers' investments, balance sheets, income statements and ratios, and is built to avoid traps like this one. Claude writes the SQL, DuckDB runs it, and you see
the answer with every query behind it.

![The app explains that the Canadian companies add up to C$11.06 billion more than OSFI's total, and shows the SQL it used](docs/answer.png)

*A real answer from the 2026-12-24 test run.*

The app was asked 64 test questions once each on Haiku 5.5, for about US$0.16 in total. All 64 main answers were correct, but three had a wrong
side remark. [See the results](#results).

## Does the insurance knowledge help?

Before the balance sheet and income statement were added, I gave the same questions, data and model (Haiku 5.5) to this app and to the general-purpose data analyst app it started from.

| | This app | Original app |
| --- | ---: | ---: |
| 24 questions used while building this app | 24 correct | 17 correct |
| 10 new questions, mostly peer analysis | 10 correct | 8 correct |
| Cost of all 34 questions (US$) | 0.06 | 0.46 |

The original mostly went wrong on double counted totals, a renamed company and a wrong label in OSFI's file. This is a small test, and this app also made
mistakes in its side remarks. [See the full comparison and its limits](#compared-with-the-original-app).

## What it covers

Three parts of return PC2, for all 15 quarters from Q1 2023 to Q3 2026:

- **Investments:** page 40.08 (Summary of investments), for Canadian and foreign insurers.
- **Balance sheet:** pages 92.10 and 92.11 (assets, liabilities and equity), for Canadian insurers only.
- **Income statement:** page 92.22, plus two totals from page 92.42, for Canadian insurers only. For the year to date, and for each quarter alone.

From the two statements the app also works out nine **ratios** for each insurer and the industry: seven insurance ratios that follow
[a 2025 proposal by Insurance Bureau of Canada](https://a.storyblok.com/f/286005117235877/5dff6ca85d/ifrs17-metrics-discussion-paper-2025.pdf), such as the
net insurance service ratio and the operating combined ratio, plus an investment yield and a return on equity. OSFI doesn't publish these. The formulas
are in [DEFINITIONS.md](DEFINITIONS.md#ratios).

**No API key?** Pick one of 12 ready-made answers in the first tab. They are real answers from a test run, word for word, and their SQL runs again on the data when you open one.

A second tab shows every line by quarter for any company or the whole industry. A third ranks insurers side by side on one ratio, with the change from a
year earlier. Neither uses Claude, so they cost nothing.
Not affiliated with or endorsed by OSFI.

**[Try it in your browser](https://osfi-pc2-analyst.streamlit.app/)**. The ready-made answers and the two tables are free and need no sign-in. You can also ask a few questions of your own for free, while
the day's free questions last. After that, asking needs your own Anthropic API key.
The app sleeps when nobody has used it for a while, so it may need a minute to wake up.

![The All quarters table, with the Canadian industry's investments by line and quarter](docs/all-quarters.png)

## Set up

Needs Python 3.12. The prepared data is included (`published/pc2.duckdb`, 5.5 MB), so there is nothing to download.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m streamlit run app.py
```

To build the data yourself from OSFI's file, which needs about 2 GB of free disk space, run `python -m osfi_pc2.fetch`. It downloads OSFI's full PC2 file (about 1.2 GB) from the
[Open Government portal](https://open.canada.ca/data/en/dataset/4c6c515f-7c44-4bb6-ab56-c5f79f75f705), compares it with the portal's checksum, loads the pages
listed above and deletes the CSV. An interrupted download carries on where it stopped. Add `--check` to see only whether there is a newer file.
If you already have the CSV, use `python -m osfi_pc2.load "path\to\the\PC2 CSV"` instead. Add `--force` to replace data you loaded before.

The app then uses your copy, in `data/`. Both stop if OSFI has published a newer file, so that new quarters are checked before they are used.

To open the app on a phone on the same home Wi-Fi, start it this way and open the "Network URL" it prints. Everyone on that network can then open it too,
so use it only on a network you trust.

```powershell
.venv\Scripts\python -m streamlit run app.py --server.address 0.0.0.0
```

The app uses `ANTHROPIC_API_KEY` if it is set. Otherwise paste a key in the sidebar; it is never saved.
Haiku 5.5 is the default model to keep the cost low.

## How it guards against wrong answers

- **Loading:** the load stops if the row count, quarters, duplicates, known check figures or subtotals are off. A failed load leaves no file behind.
- **Totals:** OSFI's industry totals are in separate tables from the companies.
- **Known problems:** queries that touch a quarter with filing errors, or compare industry figures across a break in the data, return a warning.
- **Queries:** one SELECT at a time, on the app's own tables, read-only, with a 20 second limit and at most 200 rows.
- **Figures:** the app warns when an answer contains a dollar amount or percentage that no query returned. A gap in percentage points is fine if both percentages are beside it.
- **Scope:** Claude is told to say when something isn't in the data.

## What the codes mean

[DEFINITIONS.md](DEFINITIONS.md) explains every line the app uses in plain English. It is this project's reading, not official OSFI wording.

## Known issues in the data

- On page 40.08 the Canadian companies add up to more than OSFI's Canadian total. Parents and subsidiaries reporting
  the same assets is the likely reason, but OSFI doesn't confirm it. Use the published total for industry figures.
- OSFI's Canadian total falls in Q4 2025, mostly in bonds, while the companies' own figures rise, and the gap between the two stays wider
  after that. The file doesn't explain it.
- Six TD and RBC insurers have data only from Q1 2024, which lifts the industry total that quarter.
- Quarters are fiscal quarters. Quarter-end dates in the app assume a December year-end, but federal insurers may also choose October 31,
  and those six probably do.
- Balance sheets and income statements cover Canadian insurers only. One foreign insurer files these pages, and OSFI's foreign balance sheet total doesn't balance, so the app
  leaves foreign figures out.
- Both statements show each insurer on its own, without consolidating subsidiaries. The investments line can be far from the page 40.08 total: in
  Q3 2026 it differs by more than 1% for 6 of 56 insurers. For Definity Insurance Company it is C$60 thousand, against C$8.68 billion.
- On both statements, OSFI's Canadian total is exactly the sum of the companies, so a subsidiary can be counted both on its own and inside its parent.
- In Q1 2024, TD Direct Insurance's balance sheet repeats Security National's, which adds about C$6.0 billion to OSFI's total assets. Primmum's
  assets are C$1.2 billion less than its liabilities and equity, and Security National's are C$72 million more. The app warns about that quarter.
- The Q1 2024 income statements have the same problem. TD Direct repeats all of Security National's figures, and TD General repeats its revenue and
  insurance expenses. Together they overstate the industry's revenue that quarter. Q2 2024 alone is misstated the other way. The year to date
  from Q2 2024 on is fine.
- OSFI's income figures are for the year to date. The app works out each quarter alone by subtraction, so a later correction to an earlier quarter
  lands in the later one. If an insurer stops filing partway through a year, its income drops out of the industry's next quarter. That matters most
  in Q4 2023, when Definity Financial Corporation and three others stopped.
- In Q1 2023, Suecia Re's balance sheet is out by C$6 million and Arch Insurance Canada's by C$3 thousand.
- The app's combined ratios usually differ from the ones insurers publish. Many insurers use claims before discounting, or revenue after reinsurance
  premiums, and the pages loaded here show neither.
- The investment yield leaves out stakes in affiliates and their income. That distorts it for insurers that hold most of their investments that way:
  Intact Insurance Company's comes out at 17.6% for 2025. The app marks any insurer where such stakes are more than 25% of cash and investments.
- Four companies changed name. The app uses the latest name and keeps the one reported each quarter.
- In Q1 2024 one foreign insurer's corporate private bonds are split by accounting category on the wrong row. Its balance sheet values are fine.
- Some investment grade federal bond codes carry a "Below Investment Grade" label. The app uses the code and keeps OSFI's label beside it.
- "Government - Federal" bonds may include other countries' bonds, because OSFI's instructions count OECD central governments as government.
  The file doesn't show the split.
- Values are in thousands of Canadian dollars, from OSFI's P&C return instructions
  ([units](https://www.osfi-bsif.gc.ca/en/data-forms/reporting-returns/filing-financial-returns/financial-reporting-instructions/pc-insurance-return-section-iv-detailed-instructions),
  [currency](https://www.osfi-bsif.gc.ca/en/data-forms/reporting-returns/filing-financial-returns/financial-reporting-instructions/pc-insurance-return-section-ii-filing-requirements)).

## Test

```powershell
.venv\Scripts\python -m pytest
.venv\Scripts\python evals\compare_models.py
```

The first needs no API key. The second is billed, and runs only after every expected answer in the list is marked verified, unless you add `--draft`.
Add `--all` to compare Haiku 5.5, Sonnet 5.6 and Opus 5.6, or `--everything` to run all five lists of questions.

## Results

**With ratios, all 64 questions.** Run once on 2026-12-26 with Haiku 5.5: all 64 main answers were correct, for US$0.155 in total and 5.6 seconds on
average. It was the first full run to include the ten ratio questions, and question 34 now that a combined ratio is available. Those 11 weren't new to the
app by then. A Haiku helper outside the app had answered them the day before, and some were tried in the app by hand. Three small problems that showed up
were fixed before this run: in the app's warnings, the scoring and the description of one table. Every answer was read by
hand, and three had a wrong side remark:

- Question 42: it said TD Direct's repeated amount isn't in the data. It is, at about C$6.0 billion. The app's warning now gives the amount. The question
  hasn't been rerun since.
- Question 18: it called a fall from Q4 2023 to Q1 2024 a rise, then corrected itself in the next sentence.
- Question 9: it said it added five categories of bonds, but there are three.

Since that run, the instructions no longer describe the table of ratio formulas, because Claude twice made a mistake querying it and already has the
formulas. The questions haven't been rerun with that change.

**With balance sheets and income statements.** All 54 questions were run once on 2026-12-25 with Haiku 5.5. It was the first run of the 20 new ones, 10 for
each statement. All 54 main answers were correct, for US$0.122 in total and 5.3 seconds on average. Every answer was read by hand, and three had a remark
that was wrong or missing:

- Question 53: it rightly said the fall in revenue from Q1 2024 to Q1 2025 can't be trusted, but added that the true fall may be larger. The filing
  errors make Q1 2024 too high, so the true fall is smaller, if there was one.
- Question 32: it left out two known breaks in the data when comparing Q3 2023 with Q3 2026.
- Question 5: it called page 40.08 figures unconsolidated, which doesn't hold for every insurer.

The app was then changed to address these, and five questions (5, 17, 32, 47 and 53) were run again: 5 of 5 correct, US$0.012, and the three remarks were
fixed. Question 53 had a new slip, saying OSFI's income statement total isn't a simple sum of the companies. It is. The other 49 haven't been rerun
since that change.

The scores below are from before the statements were added. Question 15, on investment income, was then right to
decline. Now that the data covers it, the expected answer is a figure.

**Before the statements were added.** After changes that added a note on federal bonds and aimed to reduce wrong side remarks, all 34 questions were run again once
on 2026-12-24 with Haiku 5.5: 34 of 34 correct, US$0.061 in total, 5.7 seconds on average. Every answer was read by hand. The three wrong side remarks
described [below](#ten-new-questions) were gone, but there was one new one: in question 23 the app said there was no figure for Q1 2023 when there is. The
app had been adjusted on all 34 questions by then, so this shows that nothing broke, not how it does on new questions.

**First run on all 15 quarters.** Run on 2026-12-24 with Haiku 5.5, 24 questions asked once each: 24 of 24 correct, US$0.040 in total,
5.0 seconds on average. Every answer was also read by hand, because the scoring only checks the main figures. No wrong figures were found,
but a few answers carried a caution about the data that the question didn't need.

**First version, Q2 and Q3 2026 only.** Run on 2026-12-24, 15 questions asked once per model:

| Model | Correct | Cost (US$) | Average time |
| --- | ---: | ---: | ---: |
| Haiku 5.5 | 15 of 15 | 0.017 | 4.0 s |
| Sonnet 5.6 | 15 of 15 | 0.269 | 3.8 s |
| Opus 5.6 | 15 of 15 | 0.567 | 5.4 s |

Read these with care:

- The app was adjusted after earlier runs on these same questions, so this isn't a test on unseen questions. Before the last changes,
  the first version scored 14 of 15 on every model. The 15-quarter version already scored 24 of 24, but some answers had wrong side remarks,
  such as naming the wrong runner-up quarter.
- Sonnet and Opus haven't been run on the 15-quarter version.
- A few dozen questions on one return is a small test. It doesn't show how the app does on harder questions.
- Costs are estimated from token counts and list prices.

## Compared with the original app

This project started from a general-purpose data analyst app (see [Credit](#credit)). To see what the OSFI knowledge adds, the original was asked
the same 24 questions on 2026-12-24, once each, with the same model (Haiku 5.5) and the same page 40.08 data.

| | This app | Original app |
| --- | ---: | ---: |
| Correct after reading every answer | 24 of 24 | 17 of 24 |
| Correct by automatic scoring | 24 of 24 | 19 of 24 |
| Cost (US$) | 0.040 | 0.365 |
| Average time | 5.0 s | 8.9 s |

The seven it got wrong:

| Question | What happened |
| --- | --- |
| 2, 3, 18 | Added OSFI's industry total to the companies already in it, so the amounts were about double |
| 10 | Counted OSFI's two industry totals as companies: 125 instead of 123 |
| 19 | Didn't find Definity Insurance Company of Canada, which was called Travelers Insurance Company of Canada at the time |
| 20 | Listed Travelers as no longer reporting, when it had only been renamed. The scoring missed this. |
| 8 | Followed OSFI's wrong label and said the figure doesn't exist. The scoring missed this. |

Units were a problem too. OSFI's file doesn't say its values are in thousands. The original often guessed that correctly, but some answers it got
right otherwise still gave amounts 1,000 times too small, such as "$4.24 million" for a rise of C$4.24 billion.

To be fair to the original:

- This app was adjusted using these same questions, and the original wasn't. That favours this app. The next section tests both on new questions.
- The original is built for any CSV or Excel file and was written for GPT-4o. This app only answers questions about this one page.
- It handled many questions well, including the quarterly trend and both questions the data can't answer.
- Almost half of its cost came from one question. It has no limit on how many rows a query returns, and it doesn't use prompt caching.
- Its questions ran four at a time and this app's ran one at a time, so the times are only a rough guide.

`evals/compare_with_original.py` runs this comparison and lists every change made to the original.

### Ten new questions

Because of that first limit, both apps were then asked [ten new questions](evals/NEW_QUESTIONS.md), mostly peer analysis, written after this app was
finished. Nothing in this app was changed between writing them and running them, and each app was run once, on 2026-12-24 with Haiku 5.5.

| | This app | Original app |
| --- | ---: | ---: |
| Correct after reading every answer | 10 of 10 | 8 of 10 |
| Correct if amounts must also be in the right units | 10 of 10 | 7 of 10 |
| Cost (US$) | 0.020 | 0.096 |
| Average time | 6.4 s | 11.1 s |

- **What the original got wrong:** in question 32 it added OSFI's industry total to the companies again. In question 30 it named the right company, but
  counted investment grade federal bonds as below investment grade because of OSFI's wrong label. In question 33 it gave billions as millions.
- **What it got right:** the rankings, shares and growth rates in the peer questions, and it correctly declined the question the data can't answer.
- **This app's side remarks weren't all right.** In question 31 it counted 18 companies correctly but named the wrong one as the smallest. In question 25
  it said no quarter was named when one was. In question 27 it suggested a renamed company was probably a different one. The app
  has since been changed to avoid these, so the ten questions no longer count as new. The scores above are from before that change.
- Ten questions is a small sample, and they were drafted by the same assistant that helped build this app, then approved by the author.

## Web version

`web/streamlit_app.py` starts the version for [Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud). It reads the
included data and ignores an `ANTHROPIC_API_KEY` set on the server, so visitors use their own key to ask questions. The two tables need no key.

**Free questions (off by default).** Add a secret named `DEMO_API_KEY` in the app's settings, and visitors without a key can ask a few questions that
you pay for: 3 per visit and 25 a day for everyone together, always on Haiku 5.5. The limits are in `osfi_pc2/config.py`. The counts are kept in memory, so
they start again when the app restarts, and the count per visit when the page is refreshed. Use a key from a separate workspace with a monthly spend limit,
because that limit always holds.
After loading a new quarter, copy `data/pc2.duckdb` to `published/pc2.duckdb`. A test checks that the two hold the same data.

## Credit

Adapted from [awesome-llm-apps](https://github.com/Shubhamsaboo/awesome-llm-apps) by Shubham Saboo, Apache-2.0. See `NOTICE` for what changed.

Contains information licensed under the [Open Government Licence - Canada](https://open.canada.ca/en/open-government-licence-canada).
