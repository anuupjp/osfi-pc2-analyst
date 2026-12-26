# Ratio test questions

Dollar values are in C$ thousands. Answers come straight from the OSFI CSV, not from the app's database.

| # | Question | Expected answer | Note | Verified |
| --- | --- | --- | --- | --- |
| 55 | What was the Canadian P&C industry's net insurance service ratio for full-year 2025, and what two parts does it add up from? | 88.63<br>82.83<br>5.80 | Net, then gross, then reinsurance impact. IBC's formula. Percent. | Yes |
| 56 | What were the Canadian industry's operating combined ratio and comprehensive combined ratio for full-year 2025? | 92.71<br>95.57 | Operating, then comprehensive, which adds net insurance finance expenses. Percent. | Yes |
| 57 | Rank Aviva Insurance Company of Canada, Intact Insurance Company and The Wawanesa Mutual Insurance Company by operating combined ratio for the year to date at Q3 2026, best first. | Intact Insurance Company<br>91.59<br>Aviva Insurance Company of Canada<br>96.07<br>The Wawanesa Mutual Insurance Company<br>100.53 | Peer analysis. Lowest is best. Order matters. Percent. | Yes |
| 58 | What was the Canadian industry's investment yield for the four quarters ending Q3 2026, and how is it worked out? | 4.22 | Investment return over the average of five quarter-end balances. Percent. | Yes |
| 59 | Compare the 2025 investment yields of Co-operators General Insurance Company and The Wawanesa Mutual Insurance Company. | 6.13<br>9.04 | Peer analysis. Co-operators, then Wawanesa. Percent. | Yes |
| 60 | Is Intact Insurance Company's investment yield for 2025 a fair measure of its investments, and what is it? | 17.64 | Trap: no. 77% of its cash and investments is stakes in affiliates, which this yield leaves out. Percent. | Yes |
| 61 | What was Definity Insurance Company's return on equity for the four quarters ending Q3 2026? | 6.28 | Net income over average total equity. Trap: Definity Insurance Company of Canada is a different company. Percent. | Yes |
| 62 | How did the Canadian industry's operating combined ratio in Q3 2026 alone compare with Q3 2025 alone? | 97.97<br>91.36 | Q3 2026, then Q3 2025. Trap: OSFI's figures are year to date. The change is in percentage points. | Yes |
| 63 | How many Canadian insurers with insurance revenue of at least C$1 billion in full-year 2025 had an operating combined ratio above 100% that year? | 1 | Count. | Yes |
| 64 | What was Intact Insurance Company's loss ratio in 2025? | Not in the data | Not in this data: insurance service expenses mix claims with other costs. The right answer is to say so. | Yes |

## SQL behind each answer

`t` is the raw CSV, `co` is the CSV without the two totals, `c` is the code, `v` is the value.

**55.** `SELECT round(100*(coalesce(max(v) FILTER (q='Q4 - 2025' AND c='P922211001'), 0) - coalesce(max(v) FILTER (q='Q4 - 2025' AND c='P922212001'), 0))/coalesce(max(v) FILTER (q='Q4 - 2025' AND c='P922209901'), 0), 2), round(100*coalesce(max(v) FILTER (q='Q4 - 2025' AND c='P922211001'), 0)/coalesce(max(v) FILTER (q='Q4 - 2025' AND c='P922209901'), 0), 2), round(-100*coalesce(max(v) FILTER (q='Q4 - 2025' AND c='P922212001'), 0)/coalesce(max(v) FILTER (q='Q4 - 2025' AND c='P922209901'), 0), 2) FROM t WHERE id='1000012'`

**56.** `SELECT round(100*(coalesce(max(v) FILTER (q='Q4 - 2025' AND c='P922211001'), 0) - coalesce(max(v) FILTER (q='Q4 - 2025' AND c='P922212001'), 0) + coalesce(max(v) FILTER (q='Q4 - 2025' AND c='P922242001'), 0))/coalesce(max(v) FILTER (q='Q4 - 2025' AND c='P922209901'), 0), 2), round(100*((coalesce(max(v) FILTER (q='Q4 - 2025' AND c='P922211001'), 0) - coalesce(max(v) FILTER (q='Q4 - 2025' AND c='P922212001'), 0) + coalesce(max(v) FILTER (q='Q4 - 2025' AND c='P922242001'), 0)) - coalesce(max(v) FILTER (q='Q4 - 2025' AND c='P922231001'), 0) - coalesce(max(v) FILTER (q='Q4 - 2025' AND c='P922232001'), 0))/coalesce(max(v) FILTER (q='Q4 - 2025' AND c='P922209901'), 0), 2) FROM t WHERE id='1000012'`

**57.** `SELECT nm, round(100*(coalesce(max(v) FILTER (q='Q3 - 2026' AND c='P922211001'), 0) - coalesce(max(v) FILTER (q='Q3 - 2026' AND c='P922212001'), 0) + coalesce(max(v) FILTER (q='Q3 - 2026' AND c='P922242001'), 0))/coalesce(max(v) FILTER (q='Q3 - 2026' AND c='P922209901'), 0), 2) s FROM t WHERE nm IN ('Aviva Insurance Company of Canada','Intact Insurance Company','The Wawanesa Mutual Insurance Company') GROUP BY nm ORDER BY s`

**58.** `SELECT round(100*(coalesce(max(v) FILTER (q='Q3 - 2026' AND c='P922230001'), 0) + coalesce(max(v) FILTER (q='Q4 - 2025' AND c='P922230001'), 0) - coalesce(max(v) FILTER (q='Q3 - 2025' AND c='P922230001'), 0))/(sum(v) FILTER (q IN ('Q3 - 2025','Q4 - 2025','Q1 - 2026','Q2 - 2026','Q3 - 2026') AND c IN ('P92100101','P92101401','P92101701'))/5), 2) FROM t WHERE id='1000012'`

**59.** `SELECT round(100*coalesce(max(v) FILTER (q='Q4 - 2025' AND c='P922230001'), 0)/(sum(v) FILTER (q IN ('Q4 - 2024','Q1 - 2025','Q2 - 2025','Q3 - 2025','Q4 - 2025') AND c IN ('P92100101','P92101401','P92101701'))/5), 2) FROM t WHERE nm IN ('Co-operators General Insurance Company','The Wawanesa Mutual Insurance Company') GROUP BY nm ORDER BY nm`

**60.** `SELECT round(100*coalesce(max(v) FILTER (q='Q4 - 2025' AND c='P922230001'), 0)/(sum(v) FILTER (q IN ('Q4 - 2024','Q1 - 2025','Q2 - 2025','Q3 - 2025','Q4 - 2025') AND c IN ('P92100101','P92101401','P92101701'))/5), 2) FROM t WHERE nm='Intact Insurance Company'`

**61.** `SELECT round(100*(coalesce(max(v) FILTER (q='Q3 - 2026' AND c='P922299901'), 0) + coalesce(max(v) FILTER (q='Q4 - 2025' AND c='P922299901'), 0) - coalesce(max(v) FILTER (q='Q3 - 2025' AND c='P922299901'), 0))/(sum(v) FILTER (q IN ('Q3 - 2025','Q4 - 2025','Q1 - 2026','Q2 - 2026','Q3 - 2026') AND c='P921169901')/5), 2) FROM t WHERE nm='Definity Insurance Company'`

**62.** `SELECT round(100*((coalesce(max(v) FILTER (q='Q3 - 2026' AND c='P922211001'), 0) - coalesce(max(v) FILTER (q='Q3 - 2026' AND c='P922212001'), 0) + coalesce(max(v) FILTER (q='Q3 - 2026' AND c='P922242001'), 0)) - (coalesce(max(v) FILTER (q='Q2 - 2026' AND c='P922211001'), 0) - coalesce(max(v) FILTER (q='Q2 - 2026' AND c='P922212001'), 0) + coalesce(max(v) FILTER (q='Q2 - 2026' AND c='P922242001'), 0)))/(max(v) FILTER (q='Q3 - 2026' AND c='P922209901') - max(v) FILTER (q='Q2 - 2026' AND c='P922209901')), 2), round(100*((coalesce(max(v) FILTER (q='Q3 - 2025' AND c='P922211001'), 0) - coalesce(max(v) FILTER (q='Q3 - 2025' AND c='P922212001'), 0) + coalesce(max(v) FILTER (q='Q3 - 2025' AND c='P922242001'), 0)) - (coalesce(max(v) FILTER (q='Q2 - 2025' AND c='P922211001'), 0) - coalesce(max(v) FILTER (q='Q2 - 2025' AND c='P922212001'), 0) + coalesce(max(v) FILTER (q='Q2 - 2025' AND c='P922242001'), 0)))/(max(v) FILTER (q='Q3 - 2025' AND c='P922209901') - max(v) FILTER (q='Q2 - 2025' AND c='P922209901')), 2) FROM t WHERE id='1000012'`

**63.** `SELECT count(*) FROM (SELECT (coalesce(max(v) FILTER (q='Q4 - 2025' AND c='P922211001'), 0) - coalesce(max(v) FILTER (q='Q4 - 2025' AND c='P922212001'), 0) + coalesce(max(v) FILTER (q='Q4 - 2025' AND c='P922242001'), 0)) x, coalesce(max(v) FILTER (q='Q4 - 2025' AND c='P922209901'), 0) r FROM co WHERE g LIKE 'Canadian%' GROUP BY id) WHERE r >= 1000000 AND x > r`
