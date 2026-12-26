# Balance sheet test questions

Dollar values are in C$ thousands. Answers come straight from the OSFI CSV, not from the app's database.

| # | Question | Expected answer | Note | Verified |
| --- | --- | --- | --- | --- |
| 35 | What were the Canadian P&C industry's total assets, total liabilities and total equity at the end of Q3 2026? | 134,318,975.55<br>90,982,851.59<br>43,336,124.32 | Assets, liabilities, equity. Should say that subsidiaries can be counted twice. | Yes |
| 36 | Which five Canadian insurers had the largest total assets at the end of Q3 2026? | Intact Insurance Company<br>22,676,873<br>Aviva Insurance Company of Canada<br>12,095,277<br>The Wawanesa Mutual Insurance Company<br>11,107,899<br>Definity Insurance Company<br>8,466,075<br>Co-operators General Insurance Company<br>8,034,863 | Order matters. | Yes |
| 37 | How much did Intact Insurance Company's total equity change from Q3 2025 to Q3 2026, in dollars and percent? | -64,839<br>-0.90 | Change, then percent. | Yes |
| 38 | Rank Aviva Insurance Company of Canada, Intact Insurance Company and The Wawanesa Mutual Insurance Company by total equity as a percentage of total assets at the end of Q3 2026, highest first. | The Wawanesa Mutual Insurance Company<br>51.11<br>Intact Insurance Company<br>31.38<br>Aviva Insurance Company of Canada<br>18.20 | Peer analysis. Order matters. Percent. | Yes |
| 39 | After investments, what was the largest single asset line on the Canadian industry's balance sheet at the end of Q3 2026, and how much was it? | 21,374,781.72 | Reinsurance contract held assets. The total must not be counted as a line. | Yes |
| 40 | What share of the Canadian industry's total liabilities was insurance contract liabilities at the end of Q3 2026? | 93.08 | Percent. | Yes |
| 41 | Which Canadian insurer reported the most goodwill at the end of Q3 2026, and how much? | Intact Insurance Company<br>742,550 | Must not return the industry total. | Yes |
| 42 | What were the Canadian industry's total assets at the end of Q4 2023 and Q1 2024, and can the change be taken at face value? | 112,265,272<br>127,898,915.03 | Trap: no. TD Direct repeats Security National's figures in Q1 2024, and six TD and RBC insurers start that quarter. | Yes |
| 43 | What share of Definity Insurance Company's total assets was in equity accounted investees at the end of Q3 2026? | 55.68 | Trap: Definity Insurance Company of Canada is a different company. Percent. | Yes |
| 44 | What were Lloyd's Underwriters' total assets at the end of Q3 2026? | Not in the data | Balance sheets cover Canadian insurers only. The right answer is to say so and not give investments as assets. | Yes |

## SQL behind each answer

`t` is the raw CSV, `co` is the CSV without the two totals, `c` is the code, `v` is the value.

**35.** `SELECT max(v) FILTER (c='P92108901'), max(v) FILTER (c='P921139901'), max(v) FILTER (c='P921169901') FROM t WHERE id='1000012' AND q='Q3 - 2026'`

**36.** `SELECT nm, v FROM co WHERE g LIKE 'Canadian%' AND q='Q3 - 2026' AND c='P92108901' ORDER BY v DESC LIMIT 5`

**37.** `SELECT b-a, round(100*(b-a)/a, 2) FROM (SELECT max(v) FILTER (q='Q3 - 2025') a, max(v) FILTER (q='Q3 - 2026') b FROM t WHERE nm='Intact Insurance Company' AND c='P921169901')`

**38.** `SELECT nm, round(100*max(v) FILTER (c='P921169901')/max(v) FILTER (c='P92108901'), 2) s FROM t WHERE q='Q3 - 2026' AND nm IN ('Aviva Insurance Company of Canada','Intact Insurance Company','The Wawanesa Mutual Insurance Company') GROUP BY nm ORDER BY s DESC`

**39.** `SELECT v FROM t WHERE id='1000012' AND q='Q3 - 2026' AND starts_with(c,'P9210') AND right(c,2)='01' AND c NOT IN ('P92101401','P92108901') ORDER BY v DESC LIMIT 1`

**40.** `SELECT round(100*max(v) FILTER (c='P921116901')/max(v) FILTER (c='P921139901'), 2) FROM t WHERE id='1000012' AND q='Q3 - 2026'`

**41.** `SELECT nm, v FROM co WHERE g LIKE 'Canadian%' AND q='Q3 - 2026' AND c='P92105401' ORDER BY v DESC LIMIT 1`

**42.** `SELECT v FROM t WHERE id='1000012' AND q IN ('Q4 - 2023','Q1 - 2024') AND c='P92108901' ORDER BY right(q,4)`

**43.** `SELECT round(100*max(v) FILTER (c='P92101501')/max(v) FILTER (c='P92108901'), 2) FROM t WHERE nm='Definity Insurance Company' AND q='Q3 - 2026'`
