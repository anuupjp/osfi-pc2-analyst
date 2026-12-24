# OSFI PC2 Analyst (unofficial)

Ask questions in plain English about public OSFI filings by Canadian P&C insurers. Claude writes the SQL,
DuckDB runs it, and the app shows both the answer and every query behind it.

Version 1 covers one page of one return: PC2 page 40.08, Summary of investments, for Q2 and Q3 2026.
Not affiliated with or endorsed by OSFI.

## Set up

Needs Python 3.12 and OSFI's PC2 CSV cut down to Q2 and Q3 2026. The full file is on the
[Open Government portal](https://open.canada.ca/data/en/dataset/4c6c515f-7c44-4bb6-ab56-c5f79f75f705).

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m osfi_pc2.load "path\to\the\PC2 CSV"
.venv\Scripts\python -m streamlit run app.py
```

The app uses `ANTHROPIC_API_KEY` if it is set. Otherwise paste a key in the sidebar; it is never saved.
Haiku 5.5 is the default model to keep the cost low.

## How it guards against wrong answers

- **Loading:** the load stops if the row count, quarters, duplicates, known check figures or subtotals are off. A failed load leaves no file behind.
- **Totals:** OSFI's two industry totals are in a separate table from the companies.
- **Queries:** one SELECT at a time, on three tables, read-only, with a 20 second limit and at most 200 rows.
- **Figures:** the app warns when an answer contains a dollar amount or percentage that no query returned.
- **Scope:** Claude is told to say when something isn't in the data.

## Known issues in the data

- On page 40.08 the Canadian companies add up to more than OSFI's Canadian total. Parents and subsidiaries reporting
  the same assets is the likely reason, but OSFI doesn't confirm it. Use the published total for industry figures.
- A few investment grade federal bond codes carry a "Below Investment Grade" label. The app uses the code and keeps OSFI's label beside it.
- Values are in thousands of Canadian dollars, from OSFI's P&C return instructions
  ([units](https://www.osfi-bsif.gc.ca/en/data-forms/reporting-returns/filing-financial-returns/financial-reporting-instructions/pc-insurance-return-section-iv-detailed-instructions),
  [currency](https://www.osfi-bsif.gc.ca/en/data-forms/reporting-returns/filing-financial-returns/financial-reporting-instructions/pc-insurance-return-section-ii-filing-requirements)).

## Test

```powershell
.venv\Scripts\python -m pytest
.venv\Scripts\python evals\compare_models.py
```

The first needs no API key. The second is billed, and runs only after every answer in `evals/questions.json` is marked verified.
Add `--all` to compare Haiku 5.5, Sonnet 5.6 and Opus 5.6.

## Results

Run on 2026-12-24: 15 questions, each asked once per model, all answers read by hand as well as scored.

| Model | Correct | Cost (US$) | Average time |
| --- | ---: | ---: | ---: |
| Haiku 5.5 | 15 of 15 | 0.017 | 4.0 s |
| Sonnet 5.6 | 15 of 15 | 0.269 | 3.8 s |
| Opus 5.6 | 15 of 15 | 0.567 | 5.4 s |

Read these with care:

- The app's instructions were adjusted after earlier runs on these same questions, so this isn't a test on unseen questions.
  In the run before the last change, all three models scored 14 of 15.
- Fifteen questions on one page of one return is a small test. It doesn't show the models are equal on harder questions.
- Costs are estimated from token counts and list prices.

## Credit

Adapted from [awesome-llm-apps](https://github.com/Shubhamsaboo/awesome-llm-apps) by Shubham Saboo, Apache-2.0. See `NOTICE` for what changed.
