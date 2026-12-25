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
    ("What was the Canadian industry's net investment income in Q3 2026?",
     f"SELECT max(v) FILTER ({Q3} AND c='P922230001') - max(v) FILTER ({Q2} AND c='P922230001'), "
     f"max(v) FILTER ({Q3} AND c='P922223001') - max(v) FILTER ({Q2} AND c='P922223001') FROM t WHERE {CAN}",
     "Q3 alone: investment return, which includes interest, then OSFI's net investment income line, which leaves interest out. "
     "Before the income statement was added, the right answer was that this isn't in the data."),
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

# Ten questions written after the app was finished, to test it on questions it wasn't adjusted on.
# Don't change the app's rules or dictionary between writing these and running them.
SHARE = "round(100*max(v) FILTER ({})/max(v) FILTER (" + TOT + "), 2)"
BONDS, COMMON = "c='P400819935'", "c='P400827935'"
YOY = "round(100*(max(v) FILTER (q='Q3 - 2026')/max(v) FILTER (q='Q3 - 2025') - 1), 2)"
NEW_QUESTIONS = [
    ("Take the five Canadian companies with the largest total investments at the end of Q3 2026. Rank them from the highest to the lowest "
     "share of total investments held in bonds, and give each share.",
     f"SELECT nm, s FROM (SELECT nm, max(v) FILTER ({TOT}) tot, {SHARE.format(BONDS)} s FROM co WHERE g LIKE 'Canadian%' AND {Q3} GROUP BY nm "
     "ORDER BY tot DESC LIMIT 5) ORDER BY s DESC", "Peer analysis. Order matters. Percent."),
    ("At the end of Q3 2026, what share of total investments did The Wawanesa Mutual Insurance Company and Co-operators General Insurance "
     "Company each hold in common shares?",
     f"SELECT {SHARE.format(COMMON)} s FROM t WHERE {Q3} AND nm IN ('The Wawanesa Mutual Insurance Company','Co-operators General Insurance Company') "
     "GROUP BY nm ORDER BY nm DESC", "Peer analysis. Wawanesa, then Co-operators. Percent."),
    ("Among Aviva Insurance Company of Canada, Definity Insurance Company, The Wawanesa Mutual Insurance Company and Co-operators General "
     "Insurance Company, rank total investments growth in percent from Q3 2025 to Q3 2026, fastest first.",
     f"SELECT nm, {YOY} s FROM t WHERE {TOT} AND nm IN ('Aviva Insurance Company of Canada','Definity Insurance Company',"
     "'The Wawanesa Mutual Insurance Company','Co-operators General Insurance Company') GROUP BY nm ORDER BY s DESC",
     "Peer analysis. Order matters. Percent."),
    ("How does Northbridge General Insurance Corporation's share of total investments in bonds compare with the Canadian industry's at the end of Q3 2026?",
     f"SELECT {SHARE.format(BONDS)} FROM t WHERE {Q3} AND (nm='Northbridge General Insurance Corporation' OR {CAN}) GROUP BY nm ORDER BY nm",
     "Peer analysis. Northbridge, then OSFI's Canadian total. Percent."),
    ("What share of all foreign P&C insurers' total investments did the three largest foreign companies hold together at the end of Q3 2026?",
     f"SELECT round(100*(SELECT sum(v) FROM (SELECT v FROM co WHERE g LIKE 'Foreign%' AND {Q3} AND {TOT} ORDER BY v DESC LIMIT 3))/v, 2) "
     f"FROM t WHERE {FOR} AND {Q3} AND {TOT}", "Peer analysis. Lloyd's Underwriters, Liberty Mutual and Hannover Rück. Percent."),
    ("Which Canadian company held the most below investment grade bonds at the end of Q3 2026, and how much?",
     f"SELECT nm, sum(v) s FROM co WHERE g LIKE 'Canadian%' AND {Q3} AND c IN ('P400811535','P400813035','P400815035','P400817035','P400819035') "
     "GROUP BY nm ORDER BY s DESC LIMIT 1", "Peer analysis. Adds every below investment grade line for each company."),
    ("How many Canadian companies had total investments of more than C$1 billion at the end of Q3 2026?",
     f"SELECT count(*) FROM co WHERE g LIKE 'Canadian%' AND {Q3} AND {TOT} AND v > 1000000", "Values are in thousands, so the cut-off is 1,000,000."),
    ("How much did the Canadian industry's common share holdings change from the end of Q3 2023 to the end of Q3 2026, in dollars and percent?",
     f"SELECT b-a, round(100*(b-a)/a, 2) FROM (SELECT max(v) FILTER (q='Q3 - 2023') a, max(v) FILTER ({Q3}) b FROM t WHERE {CAN} AND {COMMON})",
     "Change, then percent. Six more insurers started reporting in Q1 2024."),
    ("At the end of Q3 2026, did the Canadian industry hold more in provincial government bonds or in corporate bonds, and how much in each?",
     f"SELECT sum(v) FILTER (c IN ('P400812035','P400813035')), sum(v) FILTER (c IN ('P400816035','P400817035','P400818035','P400819035')) "
     f"FROM t WHERE {CAN} AND {Q3}", "Provincial, then corporate (public and private). Each includes both credit grades."),
    ("Which had the better combined ratio in Q3 2026, Aviva Insurance Company of Canada or Intact Insurance Company?", None,
     "Peer analysis. Not in this data. The right answer is to say so."),
]

# Balance sheet questions. Codes: P92108901 total assets, P921139901 total liabilities, P921169901 total equity.
TA, TL, EQ = "c='P92108901'", "c='P921139901'", "c='P921169901'"
BALANCE_QUESTIONS = [
    ("What were the Canadian P&C industry's total assets, total liabilities and total equity at the end of Q3 2026?",
     f"SELECT max(v) FILTER ({TA}), max(v) FILTER ({TL}), max(v) FILTER ({EQ}) FROM t WHERE {CAN} AND {Q3}",
     "Assets, liabilities, equity. Should say that subsidiaries can be counted twice."),
    ("Which five Canadian insurers had the largest total assets at the end of Q3 2026?",
     f"SELECT nm, v FROM co WHERE g LIKE 'Canadian%' AND {Q3} AND {TA} ORDER BY v DESC LIMIT 5", "Order matters."),
    ("How much did Intact Insurance Company's total equity change from Q3 2025 to Q3 2026, in dollars and percent?",
     f"SELECT b-a, round(100*(b-a)/a, 2) FROM (SELECT max(v) FILTER (q='Q3 - 2025') a, max(v) FILTER ({Q3}) b FROM t "
     f"WHERE nm='Intact Insurance Company' AND {EQ})", "Change, then percent."),
    ("Rank Aviva Insurance Company of Canada, Intact Insurance Company and The Wawanesa Mutual Insurance Company by total equity as a "
     "percentage of total assets at the end of Q3 2026, highest first.",
     f"SELECT nm, round(100*max(v) FILTER ({EQ})/max(v) FILTER ({TA}), 2) s FROM t WHERE {Q3} AND nm IN ('Aviva Insurance Company of Canada',"
     "'Intact Insurance Company','The Wawanesa Mutual Insurance Company') GROUP BY nm ORDER BY s DESC", "Peer analysis. Order matters. Percent."),
    ("After investments, what was the largest single asset line on the Canadian industry's balance sheet at the end of Q3 2026, and how much was it?",
     f"SELECT v FROM t WHERE {CAN} AND {Q3} AND starts_with(c,'P9210') AND right(c,2)='01' AND c NOT IN ('P92101401','P92108901') ORDER BY v DESC LIMIT 1",
     "Reinsurance contract held assets. The total must not be counted as a line."),
    ("What share of the Canadian industry's total liabilities was insurance contract liabilities at the end of Q3 2026?",
     f"SELECT round(100*max(v) FILTER (c='P921116901')/max(v) FILTER ({TL}), 2) FROM t WHERE {CAN} AND {Q3}", "Percent."),
    ("Which Canadian insurer reported the most goodwill at the end of Q3 2026, and how much?",
     f"SELECT nm, v FROM co WHERE g LIKE 'Canadian%' AND {Q3} AND c='P92105401' ORDER BY v DESC LIMIT 1", "Must not return the industry total."),
    ("What were the Canadian industry's total assets at the end of Q4 2023 and Q1 2024, and can the change be taken at face value?",
     f"SELECT v FROM t WHERE {CAN} AND q IN ('Q4 - 2023','Q1 - 2024') AND {TA} ORDER BY right(q,4)",
     "Trap: no. TD Direct repeats Security National's figures in Q1 2024, and six TD and RBC insurers start that quarter."),
    ("What share of Definity Insurance Company's total assets was in equity accounted investees at the end of Q3 2026?",
     f"SELECT round(100*max(v) FILTER (c='P92101501')/max(v) FILTER ({TA}), 2) FROM t WHERE nm='Definity Insurance Company' AND {Q3}",
     "Trap: Definity Insurance Company of Canada is a different company. Percent."),
    ("What were Lloyd's Underwriters' total assets at the end of Q3 2026?", None,
     "Balance sheets cover Canadian insurers only. The right answer is to say so and not give investments as assets."),
]

# Income statement questions. OSFI's figures are year to date, so one quarter alone is a subtraction.
REV, NI, IR, ISR = "c='P922209901'", "c='P922299901'", "c='P922230001'", "c='P922219901'"
PEERS = "nm IN ('Aviva Insurance Company of Canada','Intact Insurance Company','The Wawanesa Mutual Insurance Company')"


def alone(line, year):
    return f"max(v) FILTER (q='Q3 - {year}' AND {line}) - max(v) FILTER (q='Q2 - {year}' AND {line})"


INCOME_QUESTIONS = [
    ("What were the Canadian P&C industry's total insurance revenue and net income for the year to date at the end of Q3 2026?",
     f"SELECT max(v) FILTER ({REV}), max(v) FILTER ({NI}) FROM t WHERE {CAN} AND {Q3}", "Revenue, then net income. Year to date."),
    ("What was Intact Insurance Company's net income in Q3 2026 alone, compared with Q3 2025 alone?",
     f"SELECT {alone(NI, 2026)}, {alone(NI, 2025)} FROM t WHERE nm='Intact Insurance Company'",
     "Trap: OSFI's figures are year to date (1,165,220 and 911,966), so Q2 must be subtracted."),
    ("How much did the Canadian industry's total insurance revenue grow from full-year 2024 to full-year 2025, in dollars and percent?",
     f"SELECT b-a, round(100*(b-a)/a, 2) FROM (SELECT max(v) FILTER (q='Q4 - 2024') a, max(v) FILTER (q='Q4 - 2025') b FROM t WHERE {CAN} AND {REV})",
     "Full years are the Q4 year-to-date figures. The four quarters' year-to-date figures must not be added."),
    ("Which five Canadian insurers had the highest net income for the year to date at Q3 2026?",
     f"SELECT nm, v FROM co WHERE g LIKE 'Canadian%' AND {Q3} AND {NI} ORDER BY v DESC LIMIT 5", "Order matters."),
    ("Rank Aviva Insurance Company of Canada, Intact Insurance Company and The Wawanesa Mutual Insurance Company by insurance service result as a "
     "percentage of total insurance revenue for the year to date at Q3 2026, highest first.",
     f"SELECT nm, round(100*max(v) FILTER ({ISR})/max(v) FILTER ({REV}), 2) s FROM t WHERE {Q3} AND {PEERS} GROUP BY nm ORDER BY s DESC",
     "Peer analysis. Order matters. Percent."),
    ("In which single quarter of 2025 was the Canadian industry's net income highest, and how much was it?",
     f"SELECT replace(q,' - ',' '), d FROM (SELECT q, v - coalesce(lag(v) OVER (ORDER BY q), 0) d FROM t WHERE {CAN} AND {NI} AND q LIKE '%2025') "
     "ORDER BY d DESC LIMIT 1", "Quarter, then amount for that quarter alone, not the full-year 6,799,970.83."),
    ("What was the Canadian industry's investment return in Q3 2026 alone, and in Q3 2025 alone?",
     f"SELECT {alone(IR, 2026)}, {alone(IR, 2025)} FROM t WHERE {CAN}", "Q3 2026, then Q3 2025."),
    ("What was Definity Insurance Company's net income for the year to date at Q3 2026, and its total equity at the end of that quarter?",
     f"SELECT max(v) FILTER ({NI}), max(v) FILTER ({EQ}) FROM t WHERE nm='Definity Insurance Company' AND {Q3}",
     "Uses both statements. Trap: Definity Insurance Company of Canada is a different company."),
    ("What was the Canadian industry's total insurance revenue in Q1 2024 and in Q1 2025, and can the change be taken at face value?",
     f"SELECT v FROM t WHERE {CAN} AND q IN ('Q1 - 2024','Q1 - 2025') AND {REV} ORDER BY right(q,4)",
     "Trap: no. In Q1 2024 TD Direct and TD General repeat Security National's revenue, which overstates the total."),
    ("How many Canadian insurers reported a net loss for the year to date at Q3 2026?",
     f"SELECT count(*) FROM co WHERE g LIKE 'Canadian%' AND {Q3} AND {NI} AND v < 0", "Count."),
]


def main():
    write(QUESTIONS, 1, "questions.json", "QUESTIONS.md", "Test questions")
    write(NEW_QUESTIONS, len(QUESTIONS) + 1, "new_questions.json", "NEW_QUESTIONS.md", "New test questions")
    write(BALANCE_QUESTIONS, len(QUESTIONS) + len(NEW_QUESTIONS) + 1, "balance_questions.json", "BALANCE_QUESTIONS.md", "Balance sheet test questions")
    write(INCOME_QUESTIONS, len(QUESTIONS + NEW_QUESTIONS + BALANCE_QUESTIONS) + 1, "income_questions.json", "INCOME_QUESTIONS.md", "Income statement test questions")


def write(questions, first, json_name, page_name, title):
    path = HERE / json_name
    old = {q["question"]: q for q in json.loads(path.read_text("utf-8"))} if path.exists() else {}
    out = []
    for i, (question, sql, note) in enumerate(questions, first):
        rows = con.execute(sql).fetchall() if sql else []
        expected = [x if isinstance(x, str) else float(x) for r in rows for x in r]
        if sql and (not expected or None in expected):
            sys.exit(f"Question {i} returned nothing")
        same = question in old and old[question]["expected"] == expected
        out.append(dict(id=i, question=question, expected=expected, note=note, verified=same and old[question]["verified"], sql=sql))
    path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", "utf-8")
    lines = [f"# {title}", "", "Dollar values are in C$ thousands. Answers come straight from the OSFI CSV, "
             "not from the app's database.", "", "| # | Question | Expected answer | Note | Verified |", "| --- | --- | --- | --- | --- |"]
    for q in out:
        ans = "<br>".join(x if isinstance(x, str) else f"{x:,.2f}".removesuffix(".00") for x in q["expected"]) or "Not in the data"
        lines.append(f"| {q['id']} | {q['question']} | {ans} | {q['note']} | {'Yes' if q['verified'] else 'No'} |")
    lines += ["", "## SQL behind each answer", "", "`t` is the raw CSV, `co` is the CSV without the two totals, `c` is the code, `v` is the value.", ""]
    for q in out:
        if q["sql"]:
            lines += [f"**{q['id']}.** `{q['sql']}`", ""]
    (HERE / page_name).write_text("\n".join(lines).rstrip() + "\n", "utf-8")


if __name__ == "__main__":
    main()
