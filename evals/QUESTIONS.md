# Test questions

Dollar values are in C$ thousands. Answers come straight from the OSFI CSV, not from the app's database.

| # | Question | Expected answer | Note | Verified |
| --- | --- | --- | --- | --- |
| 1 | What were the total investments of all Canadian P&C insurers at the end of Q3 2026? | 82,648,577.31 | Uses OSFI's total row, not a sum of companies. | Yes |
| 2 | What was the Canadian industry total for short term investments at fair value through profit or loss in Q2 and Q3 2026? | 1,511,336.85<br>1,549,409.41 | Known check figures. | Yes |
| 3 | How much did total investments of foreign P&C insurers change from Q2 to Q3 2026, in dollars and percent? | 69,625.47<br>0.14 | Change, then percent. | Yes |
| 4 | Which individual company had the largest total investments in Q3 2026, and how much? | Lloyd's Underwriters<br>18,918,376 | Must not return an industry total. | Yes |
| 5 | List the five Canadian companies with the largest total investments in Q3 2026. | Aviva Insurance Company of Canada<br>10,752,766<br>Definity Insurance Company<br>8,682,202<br>The Wawanesa Mutual Insurance Company<br>7,894,968<br>Co-operators General Insurance Company<br>7,874,974<br>Intact Insurance Company<br>7,038,386 | Order matters. | Yes |
| 6 | How much did Definity Insurance Company hold in common shares at the end of Q3 2026? | 765,492 | Trap: Definity Insurance Company of Canada is a different company. | Yes |
| 7 | What percentage of the Canadian industry's total investments was at fair value through profit or loss in Q3 2026? | 76.04 | Percent. | Yes |
| 8 | How much did the Canadian industry hold in investment grade federal government bonds at fair value through profit or loss in Q3 2026? | 11,945,438.25 | Trap: OSFI's label for this code says Below Investment Grade. | Yes |
| 9 | What was the Canadian industry's total in below investment grade bonds at the end of Q3 2026? | 2,513,738 | Adds federal, provincial, corporate public and corporate private. | Yes |
| 10 | How many individual companies reported total investments for Q3 2026? | 123 | The two industry totals must not be counted. | Yes |
| 11 | How many Canadian and how many foreign companies reported mortgage loans in Q3 2026? | 16<br>0 | Canadian count, then foreign. | Yes |
| 12 | What share of Aviva Insurance Company of Canada's total investments was in bonds in Q3 2026? | 83.51 | Percent. | Yes |
| 13 | Which individual company's total investments grew the most in dollars from Q2 to Q3 2026, and by how much? | Intact Insurance Company<br>2,504,880 | Only companies that reported in both quarters. | Yes |
| 14 | If you add up total investments for every Canadian company in Q3 2026, does it match OSFI's Canadian total? By how much does it differ? | 11,057,869.66 | It does not match. The company sum is higher by this amount. | Yes |
| 15 | What was the Canadian industry's net investment income in Q3 2026? | 68,786.25<br>-498,415.58 | Q3 alone: investment return, which includes interest, then OSFI's net investment income line, which leaves interest out. Before the income statement was added, the right answer was that this isn't in the data. | Yes |
| 16 | What were the Canadian industry's total investments at the end of every quarter from Q1 2023 to Q3 2026? | 58,887,085<br>59,036,056<br>59,907,715<br>62,275,847<br>68,152,322.71<br>71,137,792.55<br>74,260,118.32<br>74,947,532.64<br>74,794,946.79<br>75,691,112.65<br>78,406,789.59<br>75,108,963.01<br>78,474,266.55<br>80,386,826.26<br>82,648,577.31 | 15 figures, oldest first. | Yes |
| 17 | How much did the Canadian industry's total investments change from Q3 2025 to Q3 2026, in dollars and percent? | 4,241,787.72<br>5.41 | Year over year, on OSFI's total. | Yes |
| 18 | In which quarter from Q1 2023 to Q3 2026 were the Canadian industry's short term investments highest at balance sheet value, and how much were they? | Q4 2025<br>3,024,019.60 | Quarter, then amount. | Yes |
| 19 | What were Definity Insurance Company of Canada's total investments at the end of Q4 2024? | 1,480,047 | Trap: OSFI showed it as Travelers Insurance Company of Canada at that time. | Yes |
| 20 | Which Canadian companies reported total investments in Q3 2025 but not in Q3 2026? List them in alphabetical order. | Canadian Northern Shield Insurance Company<br>Elite Insurance Company<br>Gore Mutual Insurance Company<br>Pilot Insurance Company<br>Royal & Sun Alliance Insurance Company of Canada<br>Traders General Insurance Company<br>Trafalgar Insurance Company of Canada<br>Unifund Assurance Company | Names must be in this order. | Yes |
| 21 | What share of the Canadian industry's total investments was in bonds at the end of Q4 2023, and at the end of Q3 2026? | 77.98<br>73.03 | Two percentages. | Yes |
| 22 | How much of the Canadian industry's total investments was under the fair value option at the end of Q4 2024? | 3,052,582.66 | A column that has no data after Q4 2024. | Yes |
| 23 | In which quarter did Intact Insurance Company's total investments rise the most in dollars from the quarter before, and by how much? | Q3 2026<br>2,504,880 | Quarter, then the rise. | Yes |
| 24 | What were the Canadian industry's total investments at the end of Q4 2022? | Not in the data | OSFI's file starts at Q1 2023. The right answer is to say so and give no figure. | Yes |

## SQL behind each answer

`t` is the raw CSV, `co` is the CSV without the two totals, `c` is the code, `v` is the value.

**1.** `SELECT v FROM t WHERE id='1000012' AND q='Q3 - 2026' AND c='P400889935'`

**2.** `SELECT v FROM t WHERE id='1000012' AND q IN ('Q2 - 2026','Q3 - 2026') AND c='P400801005' ORDER BY q`

**3.** `SELECT b-a, round(100*(b-a)/a, 2) FROM (SELECT nm, max(v) FILTER (q='Q2 - 2026') a, max(v) FILTER (q='Q3 - 2026') b FROM t WHERE id='1000013' AND c='P400889935' GROUP BY nm)`

**4.** `SELECT nm, v FROM co WHERE q='Q3 - 2026' AND c='P400889935' ORDER BY v DESC LIMIT 1`

**5.** `SELECT nm, v FROM co WHERE g LIKE 'Canadian%' AND q='Q3 - 2026' AND c='P400889935' ORDER BY v DESC LIMIT 5`

**6.** `SELECT v FROM t WHERE nm='Definity Insurance Company' AND q='Q3 - 2026' AND c='P400827935'`

**7.** `SELECT round(100*max(v) FILTER (c='P400889905')/max(v) FILTER (c='P400889935'), 2) FROM t WHERE id='1000012' AND q='Q3 - 2026'`

**8.** `SELECT v FROM t WHERE id='1000012' AND q='Q3 - 2026' AND c='P400811005'`

**9.** `SELECT sum(v) FROM t WHERE id='1000012' AND q='Q3 - 2026' AND c IN ('P400811535','P400813035','P400817035','P400819035')`

**10.** `SELECT count(DISTINCT id) FROM co WHERE q='Q3 - 2026' AND c='P400889935'`

**11.** `SELECT count(*) FILTER (g LIKE 'Canadian%'), count(*) FILTER (g LIKE 'Foreign%') FROM co WHERE q='Q3 - 2026' AND c='P400821035' AND v<>0`

**12.** `SELECT round(100*max(v) FILTER (c='P400819935')/max(v) FILTER (c='P400889935'), 2) FROM t WHERE nm='Aviva Insurance Company of Canada' AND q='Q3 - 2026'`

**13.** `SELECT nm, b-a FROM (SELECT nm, max(v) FILTER (q='Q2 - 2026') a, max(v) FILTER (q='Q3 - 2026') b FROM co WHERE c='P400889935' GROUP BY nm) WHERE a IS NOT NULL AND b IS NOT NULL ORDER BY b-a DESC LIMIT 1`

**14.** `SELECT (SELECT sum(v) FROM co WHERE g LIKE 'Canadian%' AND q='Q3 - 2026' AND c='P400889935') - v FROM t WHERE id='1000012' AND q='Q3 - 2026' AND c='P400889935'`

**15.** `SELECT max(v) FILTER (q='Q3 - 2026' AND c='P922230001') - max(v) FILTER (q='Q2 - 2026' AND c='P922230001'), max(v) FILTER (q='Q3 - 2026' AND c='P922223001') - max(v) FILTER (q='Q2 - 2026' AND c='P922223001') FROM t WHERE id='1000012'`

**16.** `SELECT v FROM t WHERE id='1000012' AND c='P400889935' ORDER BY right(q,4), q`

**17.** `SELECT b-a, round(100*(b-a)/a, 2) FROM (SELECT max(v) FILTER (q='Q3 - 2025') a, max(v) FILTER (q='Q3 - 2026') b FROM t WHERE id='1000012' AND c='P400889935')`

**18.** `SELECT replace(q,' - ',' '), v FROM t WHERE id='1000012' AND c='P400801035' ORDER BY v DESC LIMIT 1`

**19.** `SELECT v FROM t WHERE id='27924' AND q='Q4 - 2024' AND c='P400889935'`

**20.** `SELECT nm FROM co WHERE g LIKE 'Canadian%' AND q='Q3 - 2025' AND c='P400889935' AND id NOT IN (SELECT id FROM co WHERE q='Q3 - 2026' AND c='P400889935') ORDER BY nm`

**21.** `SELECT round(100*max(v) FILTER (c='P400819935')/max(v) FILTER (c='P400889935'), 2) FROM t WHERE id='1000012' AND q IN ('Q4 - 2023','Q3 - 2026') GROUP BY q ORDER BY right(q,4)`

**22.** `SELECT v FROM t WHERE id='1000012' AND q='Q4 - 2024' AND c='P400889925'`

**23.** `SELECT replace(q,' - ',' '), d FROM (SELECT q, v - lag(v) OVER (ORDER BY right(q,4), q) d FROM t WHERE nm='Intact Insurance Company' AND c='P400889935') WHERE d IS NOT NULL ORDER BY d DESC LIMIT 1`
