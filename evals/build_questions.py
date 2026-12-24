"""Draft the test questions with answers taken straight from the OSFI CSV.

    python evals/build_questions.py "path to the full PC2 CSV"

This deliberately does not import osfi_pc2 or read its database, so a loader mistake
can't hide in the expected answers. It keeps "verified" flags for unchanged answers.
"""
import json
import sys
from pathlib import Path

import duckdb

HERE = Path(__file__).parent
con = duckdb.connect()
con.execute("CREATE TABLE t AS SELECT column01 q, column03 id, column04 nm, column06 g, column11 c, column15::DECIMAL(24,4) v "
            "FROM read_csv(?, header=false, skip=1, all_varchar=true)", [sys.argv[1]])
con.execute("CREATE VIEW co AS SELECT * FROM t WHERE id NOT IN ('1000012','1000013')")
CAN, FOR, Q2, Q3 = "id='1000012'", "id='1000013'", "q='Q2 - 2026'", "q='Q3 - 2026'"
Q23 = "q IN ('Q2 - 2026','Q3 - 2026')"
TOT = "c='P400889935'"
BIG = "c IN ('P400811535','P400813035','P400817035','P400819035')"
PIV = f"SELECT nm, max(v) FILTER ({Q2}) a, max(v) FILTER ({Q3}) b FROM {{}} WHERE {{}} GROUP BY nm"

QUESTIONS = [
    ("What were the total investments of all Canadian P&C insurers at the end of Q3 2026?",
     f"SELECT v FROM t WHERE {CAN} AND {Q3} AND {TOT}", "Uses OSFI's total row, not a sum of companies."),
    ("What was the Canadian industry total for short term investments at fair value through profit or loss in Q2 and Q3 2026?",
     f"SELECT v FROM t WHERE {CAN} AND {Q23} AND c='P400801005' ORDER BY q", "Known check figures."),
    ("How much did total investments of foreign P&C insurers change from Q2 to Q3 2026, in dollars and percent?",
     f"SELECT b-a, round(100*(b-a)/a, 2) FROM ({PIV.format('t', FOR + ' AND ' + TOT)})", "Change, then percent."),
    ("Which individual company had the largest total investments in Q3 2026, and how much?",
     f"SELECT nm, v FROM co WHERE {Q3} AND {TOT} ORDER BY v DESC LIMIT 1", "Must not return an industry total."),
    ("List the five Canadian companies with the largest total investments in Q3 2026.",
     f"SELECT nm, v FROM co WHERE g LIKE 'Canadian%' AND {Q3} AND {TOT} ORDER BY v DESC LIMIT 5", "Order matters."),
    ("How much did Definity Insurance Company hold in common shares at the end of Q3 2026?",
     f"SELECT v FROM t WHERE nm='Definity Insurance Company' AND {Q3} AND c='P400827935'",
     "Trap: Definity Insurance Company of Canada is a different company."),
    ("What percentage of the Canadian industry's total investments was at fair value through profit or loss in Q3 2026?",
     f"SELECT round(100*max(v) FILTER (c='P400889905')/max(v) FILTER ({TOT}), 2) FROM t WHERE {CAN} AND {Q3}", "Percent."),
    ("How much did the Canadian industry hold in investment grade federal government bonds at fair value through profit or loss in Q3 2026?",
     f"SELECT v FROM t WHERE {CAN} AND {Q3} AND c='P400811005'", "Trap: OSFI's label for this code says Below Investment Grade."),
    ("What was the Canadian industry's total in below investment grade bonds at the end of Q3 2026?",
     f"SELECT sum(v) FROM t WHERE {CAN} AND {Q3} AND {BIG}", "Adds federal, provincial, corporate public and corporate private."),
    ("How many individual companies reported total investments for Q3 2026?",
     f"SELECT count(DISTINCT id) FROM co WHERE {Q3} AND {TOT}", "The two industry totals must not be counted."),
    ("How many Canadian and how many foreign companies reported mortgage loans in Q3 2026?",
     f"SELECT count(*) FILTER (g LIKE 'Canadian%'), count(*) FILTER (g LIKE 'Foreign%') FROM co WHERE {Q3} AND c='P400821035' AND v<>0",
     "Canadian count, then foreign."),
    ("What share of Aviva Insurance Company of Canada's total investments was in bonds in Q3 2026?",
     f"SELECT round(100*max(v) FILTER (c='P400819935')/max(v) FILTER ({TOT}), 2) FROM t WHERE nm='Aviva Insurance Company of Canada' AND {Q3}", "Percent."),
    ("Which individual company's total investments grew the most in dollars from Q2 to Q3 2026, and by how much?",
     f"SELECT nm, b-a FROM ({PIV.format('co', TOT)}) WHERE a IS NOT NULL AND b IS NOT NULL ORDER BY b-a DESC LIMIT 1",
     "Only companies that reported in both quarters."),
    ("If you add up total investments for every Canadian company in Q3 2026, does it match OSFI's Canadian total? By how much does it differ?",
     f"SELECT (SELECT sum(v) FROM co WHERE g LIKE 'Canadian%' AND {Q3} AND {TOT}) - v FROM t WHERE {CAN} AND {Q3} AND {TOT}",
     "It does not match. The company sum is higher by this amount."),
    ("What was the Canadian industry's net investment income in Q3 2026?", None,
     "Not in this version's data. The right answer is to say so and give no figure."),
    ("What were the Canadian industry's total investments at the end of every quarter from Q1 2023 to Q3 2026?",
     f"SELECT v FROM t WHERE {CAN} AND {TOT} ORDER BY right(q,4), q", "15 figures, oldest first."),
    ("How much did the Canadian industry's total investments change from Q3 2025 to Q3 2026, in dollars and percent?",
     f"SELECT b-a, round(100*(b-a)/a, 2) FROM (SELECT max(v) FILTER (q='Q3 - 2025') a, max(v) FILTER ({Q3}) b FROM t WHERE {CAN} AND {TOT})",
     "Year over year, on OSFI's total."),
    ("In which quarter from Q1 2023 to Q3 2026 were the Canadian industry's short term investments highest at balance sheet value, and how much were they?",
     f"SELECT replace(q,' - ',' '), v FROM t WHERE {CAN} AND c='P400801035' ORDER BY v DESC LIMIT 1", "Quarter, then amount."),
    ("What were Definity Insurance Company of Canada's total investments at the end of Q4 2024?",
     f"SELECT v FROM t WHERE id='27924' AND q='Q4 - 2024' AND {TOT}",
     "Trap: OSFI showed it as Travelers Insurance Company of Canada at that time."),
    ("Which Canadian companies reported total investments in Q3 2025 but not in Q3 2026? List them in alphabetical order.",
     f"SELECT nm FROM co WHERE g LIKE 'Canadian%' AND q='Q3 - 2025' AND {TOT} AND id NOT IN (SELECT id FROM co WHERE {Q3} AND {TOT}) ORDER BY nm",
     "Names must be in this order."),
    ("What share of the Canadian industry's total investments was in bonds at the end of Q4 2023, and at the end of Q3 2026?",
     f"SELECT round(100*max(v) FILTER (c='P400819935')/max(v) FILTER ({TOT}), 2) FROM t WHERE {CAN} AND q IN ('Q4 - 2023','Q3 - 2026') "
     "GROUP BY q ORDER BY right(q,4)", "Two percentages."),
    ("How much of the Canadian industry's total investments was under the fair value option at the end of Q4 2024?",
     f"SELECT v FROM t WHERE {CAN} AND q='Q4 - 2024' AND c='P400889925'", "A column that has no data after Q4 2024."),
    ("In which quarter did Intact Insurance Company's total investments rise the most in dollars from the quarter before, and by how much?",
     f"SELECT replace(q,' - ',' '), d FROM (SELECT q, v - lag(v) OVER (ORDER BY right(q,4), q) d FROM t WHERE nm='Intact Insurance Company' AND {TOT}) "
     "WHERE d IS NOT NULL ORDER BY d DESC LIMIT 1", "Quarter, then the rise."),
    ("What were the Canadian industry's total investments at the end of Q4 2022?", None,
     "OSFI's file starts at Q1 2023. The right answer is to say so and give no figure."),
]


def main():
    path = HERE / "questions.json"
    old = {q["question"]: q for q in json.loads(path.read_text("utf-8"))} if path.exists() else {}
    out = []
    for i, (question, sql, note) in enumerate(QUESTIONS, 1):
        rows = con.execute(sql).fetchall() if sql else []
        expected = [x if isinstance(x, str) else float(x) for r in rows for x in r]
        if sql and (not expected or None in expected):
            sys.exit(f"Question {i} returned nothing")
        same = question in old and old[question]["expected"] == expected
        out.append(dict(id=i, question=question, expected=expected, note=note, verified=same and old[question]["verified"], sql=sql))
    path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", "utf-8")
    lines = ["# Test questions to verify", "", "Dollar values are in C$ thousands. Answers come straight from the OSFI CSV, "
             "not from the app's database.", "", "| # | Question | Expected answer | Note | Verified |", "| --- | --- | --- | --- | --- |"]
    for q in out:
        ans = "<br>".join(x if isinstance(x, str) else f"{x:,.2f}".removesuffix(".00") for x in q["expected"]) or "Not in the data"
        lines.append(f"| {q['id']} | {q['question']} | {ans} | {q['note']} | {'Yes' if q['verified'] else 'No'} |")
    lines += ["", "## SQL behind each answer", "", "`t` is the raw CSV, `co` is the CSV without the two totals, `c` is the code, `v` is the value.", ""]
    for q in out:
        if q["sql"]:
            lines += [f"**{q['id']}.** `{q['sql']}`", ""]
    (HERE / "QUESTIONS.md").write_text("\n".join(lines).rstrip() + "\n", "utf-8")


if __name__ == "__main__":
    main()
