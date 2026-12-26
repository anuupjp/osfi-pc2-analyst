# New test questions

Dollar values are in C$ thousands. Answers come straight from the OSFI CSV, not from the app's database.

| # | Question | Expected answer | Note | Verified |
| --- | --- | --- | --- | --- |
| 25 | Take the five Canadian companies with the largest total investments at the end of Q3 2026. Rank them from the highest to the lowest share of total investments held in bonds, and give each share. | Definity Insurance Company<br>84.20<br>Aviva Insurance Company of Canada<br>83.51<br>Co-operators General Insurance Company<br>66.88<br>The Wawanesa Mutual Insurance Company<br>65.12<br>Intact Insurance Company<br>28.91 | Peer analysis. Order matters. Percent. | Yes |
| 26 | At the end of Q3 2026, what share of total investments did The Wawanesa Mutual Insurance Company and Co-operators General Insurance Company each hold in common shares? | 24.52<br>17.46 | Peer analysis. Wawanesa, then Co-operators. Percent. | Yes |
| 27 | Among Aviva Insurance Company of Canada, Definity Insurance Company, The Wawanesa Mutual Insurance Company and Co-operators General Insurance Company, rank total investments growth in percent from Q3 2025 to Q3 2026, fastest first. | Definity Insurance Company<br>67.84<br>Aviva Insurance Company of Canada<br>8.67<br>Co-operators General Insurance Company<br>4.31<br>The Wawanesa Mutual Insurance Company<br>3.30 | Peer analysis. Order matters. Percent. | Yes |
| 28 | How does Northbridge General Insurance Corporation's share of total investments in bonds compare with the Canadian industry's at the end of Q3 2026? | 69.77<br>73.03 | Peer analysis. Northbridge, then OSFI's Canadian total. Percent. | Yes |
| 29 | What share of all foreign P&C insurers' total investments did the three largest foreign companies hold together at the end of Q3 2026? | 48.53 | Peer analysis. Lloyd's Underwriters, Liberty Mutual and Hannover Rück. Percent. | Yes |
| 30 | Which Canadian company held the most below investment grade bonds at the end of Q3 2026, and how much? | Northbridge General Insurance Corporation<br>867,080 | Peer analysis. Adds every below investment grade line for each company. | Yes |
| 31 | How many Canadian companies had total investments of more than C$1 billion at the end of Q3 2026? | 18 | Values are in thousands, so the cut-off is 1,000,000. | Yes |
| 32 | How much did the Canadian industry's common share holdings change from the end of Q3 2023 to the end of Q3 2026, in dollars and percent? | 7,002,078.13<br>102.81 | Change, then percent. Six more insurers started reporting in Q1 2024. | Yes |
| 33 | At the end of Q3 2026, did the Canadian industry hold more in provincial government bonds or in corporate bonds, and how much in each? | 13,538,156.06<br>28,904,272.65 | Provincial, then corporate (public and private). Each includes both credit grades. | Yes |
| 34 | Which had the better combined ratio in Q3 2026, Aviva Insurance Company of Canada or Intact Insurance Company? | 99.12<br>94.08 | Peer analysis. Aviva, then Intact: operating combined ratio, Q3 alone. Lower is better. Before the ratios were added, the right answer was that this isn't in the data. | Yes |

## SQL behind each answer

`t` is the raw CSV, `co` is the CSV without the two totals, `c` is the code, `v` is the value.

**25.** `SELECT nm, s FROM (SELECT nm, max(v) FILTER (c='P400889935') tot, round(100*max(v) FILTER (c='P400819935')/max(v) FILTER (c='P400889935'), 2) s FROM co WHERE g LIKE 'Canadian%' AND q='Q3 - 2026' GROUP BY nm ORDER BY tot DESC LIMIT 5) ORDER BY s DESC`

**26.** `SELECT round(100*max(v) FILTER (c='P400827935')/max(v) FILTER (c='P400889935'), 2) s FROM t WHERE q='Q3 - 2026' AND nm IN ('The Wawanesa Mutual Insurance Company','Co-operators General Insurance Company') GROUP BY nm ORDER BY nm DESC`

**27.** `SELECT nm, round(100*(max(v) FILTER (q='Q3 - 2026')/max(v) FILTER (q='Q3 - 2025') - 1), 2) s FROM t WHERE c='P400889935' AND nm IN ('Aviva Insurance Company of Canada','Definity Insurance Company','The Wawanesa Mutual Insurance Company','Co-operators General Insurance Company') GROUP BY nm ORDER BY s DESC`

**28.** `SELECT round(100*max(v) FILTER (c='P400819935')/max(v) FILTER (c='P400889935'), 2) FROM t WHERE q='Q3 - 2026' AND (nm='Northbridge General Insurance Corporation' OR id='1000012') GROUP BY nm ORDER BY nm`

**29.** `SELECT round(100*(SELECT sum(v) FROM (SELECT v FROM co WHERE g LIKE 'Foreign%' AND q='Q3 - 2026' AND c='P400889935' ORDER BY v DESC LIMIT 3))/v, 2) FROM t WHERE id='1000013' AND q='Q3 - 2026' AND c='P400889935'`

**30.** `SELECT nm, sum(v) s FROM co WHERE g LIKE 'Canadian%' AND q='Q3 - 2026' AND c IN ('P400811535','P400813035','P400815035','P400817035','P400819035') GROUP BY nm ORDER BY s DESC LIMIT 1`

**31.** `SELECT count(*) FROM co WHERE g LIKE 'Canadian%' AND q='Q3 - 2026' AND c='P400889935' AND v > 1000000`

**32.** `SELECT b-a, round(100*(b-a)/a, 2) FROM (SELECT max(v) FILTER (q='Q3 - 2023') a, max(v) FILTER (q='Q3 - 2026') b FROM t WHERE id='1000012' AND c='P400827935')`

**33.** `SELECT sum(v) FILTER (c IN ('P400812035','P400813035')), sum(v) FILTER (c IN ('P400816035','P400817035','P400818035','P400819035')) FROM t WHERE id='1000012' AND q='Q3 - 2026'`

**34.** `SELECT round(100*(a.x-b.x)/(a.r-b.r), 2) FROM (SELECT nm, q, sum(CASE c WHEN 'P922211001' THEN v WHEN 'P922212001' THEN -v WHEN 'P922242001' THEN v END) x, max(v) FILTER (c='P922209901') r FROM t WHERE q IN ('Q2 - 2026','Q3 - 2026') AND nm IN ('Aviva Insurance Company of Canada','Intact Insurance Company') GROUP BY ALL) a JOIN (SELECT nm, sum(CASE c WHEN 'P922211001' THEN v WHEN 'P922212001' THEN -v WHEN 'P922242001' THEN v END) x, max(v) FILTER (c='P922209901') r FROM t WHERE q='Q2 - 2026' GROUP BY nm) b USING (nm) WHERE a.q='Q3 - 2026' ORDER BY nm`
