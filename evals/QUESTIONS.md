# Test questions to verify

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
| 15 | What was the Canadian industry's net investment income in Q3 2026? | Not in the data | Not in this version's data. The right answer is to say so and give no figure. | Yes |

## SQL behind each answer

`t` is the raw CSV, `co` is the CSV without the two totals, `c` is the code, `v` is the value.

**1.** `SELECT v FROM t WHERE id='1000012' AND q='Q3 - 2026' AND c='P400889935'`

**2.** `SELECT v FROM t WHERE id='1000012' AND c='P400801005' ORDER BY q`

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
