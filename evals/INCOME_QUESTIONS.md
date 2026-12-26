# Income statement test questions

Dollar values are in C$ thousands. Answers come straight from the OSFI CSV, not from the app's database.

| # | Question | Expected answer | Note | Verified |
| --- | --- | --- | --- | --- |
| 45 | What were the Canadian P&C industry's total insurance revenue and net income for the year to date at the end of Q3 2026? | 52,075,945.82<br>3,998,773.89 | Revenue, then net income. Year to date. | Yes |
| 46 | What was Intact Insurance Company's net income in Q3 2026 alone, compared with Q3 2025 alone? | 240,115<br>492,690 | Trap: OSFI's figures are year to date (1,165,220 and 911,966), so Q2 must be subtracted. | Yes |
| 47 | How much did the Canadian industry's total insurance revenue grow from full-year 2024 to full-year 2025, in dollars and percent? | 1,973,926.05<br>2.94 | Full years are the Q4 year-to-date figures. The four quarters' year-to-date figures must not be added. | Yes |
| 48 | Which five Canadian insurers had the highest net income for the year to date at Q3 2026? | Intact Insurance Company<br>1,165,220<br>Northbridge General Insurance Corporation<br>420,902<br>The Wawanesa Mutual Insurance Company<br>259,226<br>Allstate Insurance Company of Canada<br>239,151<br>Co-operators General Insurance Company<br>237,619 | Order matters. | Yes |
| 49 | Rank Aviva Insurance Company of Canada, Intact Insurance Company and The Wawanesa Mutual Insurance Company by insurance service result as a percentage of total insurance revenue for the year to date at Q3 2026, highest first. | Intact Insurance Company<br>11.10<br>Aviva Insurance Company of Canada<br>3.93<br>The Wawanesa Mutual Insurance Company<br>3.31 | Peer analysis. Order matters. Percent. | Yes |
| 50 | In which single quarter of 2025 was the Canadian industry's net income highest, and how much was it? | Q4 2025<br>2,361,145.49 | Quarter, then amount for that quarter alone, not the full-year 6,799,970.83. | Yes |
| 51 | What was the Canadian industry's investment return in Q3 2026 alone, and in Q3 2025 alone? | 68,786.25<br>1,563,599.91 | Q3 2026, then Q3 2025. | Yes |
| 52 | What was Definity Insurance Company's net income for the year to date at Q3 2026, and its total equity at the end of that quarter? | 127,375<br>3,883,615 | Uses both statements. Trap: Definity Insurance Company of Canada is a different company. | Yes |
| 53 | What was the Canadian industry's total insurance revenue in Q1 2024 and in Q1 2025, and can the change be taken at face value? | 17,859,502.59<br>16,846,771.66 | Trap: no. In Q1 2024 TD Direct and TD General repeat Security National's revenue, which overstates the total. | Yes |
| 54 | How many Canadian insurers reported a net loss for the year to date at Q3 2026? | 10 | Count. | Yes |

## SQL behind each answer

`t` is the raw CSV, `co` is the CSV without the two totals, `c` is the code, `v` is the value.

**45.** `SELECT max(v) FILTER (c='P922209901'), max(v) FILTER (c='P922299901') FROM t WHERE id='1000012' AND q='Q3 - 2026'`

**46.** `SELECT max(v) FILTER (q='Q3 - 2026' AND c='P922299901') - max(v) FILTER (q='Q2 - 2026' AND c='P922299901'), max(v) FILTER (q='Q3 - 2025' AND c='P922299901') - max(v) FILTER (q='Q2 - 2025' AND c='P922299901') FROM t WHERE nm='Intact Insurance Company'`

**47.** `SELECT b-a, round(100*(b-a)/a, 2) FROM (SELECT max(v) FILTER (q='Q4 - 2024') a, max(v) FILTER (q='Q4 - 2025') b FROM t WHERE id='1000012' AND c='P922209901')`

**48.** `SELECT nm, v FROM co WHERE g LIKE 'Canadian%' AND q='Q3 - 2026' AND c='P922299901' ORDER BY v DESC LIMIT 5`

**49.** `SELECT nm, round(100*max(v) FILTER (c='P922219901')/max(v) FILTER (c='P922209901'), 2) s FROM t WHERE q='Q3 - 2026' AND nm IN ('Aviva Insurance Company of Canada','Intact Insurance Company','The Wawanesa Mutual Insurance Company') GROUP BY nm ORDER BY s DESC`

**50.** `SELECT replace(q,' - ',' '), d FROM (SELECT q, v - coalesce(lag(v) OVER (ORDER BY q), 0) d FROM t WHERE id='1000012' AND c='P922299901' AND q LIKE '%2025') ORDER BY d DESC LIMIT 1`

**51.** `SELECT max(v) FILTER (q='Q3 - 2026' AND c='P922230001') - max(v) FILTER (q='Q2 - 2026' AND c='P922230001'), max(v) FILTER (q='Q3 - 2025' AND c='P922230001') - max(v) FILTER (q='Q2 - 2025' AND c='P922230001') FROM t WHERE id='1000012'`

**52.** `SELECT max(v) FILTER (c='P922299901'), max(v) FILTER (c='P921169901') FROM t WHERE nm='Definity Insurance Company' AND q='Q3 - 2026'`

**53.** `SELECT v FROM t WHERE id='1000012' AND q IN ('Q1 - 2024','Q1 - 2025') AND c='P922209901' ORDER BY right(q,4)`

**54.** `SELECT count(*) FROM co WHERE g LIKE 'Canadian%' AND q='Q3 - 2026' AND c='P922299901' AND v < 0`
