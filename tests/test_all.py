"""Everything that can be checked without an API key. No network calls are made."""
import csv
import json
import sys
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "evals")]
from grade import grade, number_in_text  # noqa: E402

from osfi_pc2 import agent  # noqa: E402
from osfi_pc2.browse import balance_by_quarter, balance_choices, by_quarter, choices, compare_choices, compare_insurers, income_by_quarter, measures, ratios_by_quarter  # noqa: E402
from osfi_pc2.config import DB_PATH, PUBLISHED_PATH, ROW_CAP, data_path  # noqa: E402
from osfi_pc2.dictionary import describe  # noqa: E402
from osfi_pc2.figures import unsupported  # noqa: E402
from osfi_pc2.load import LoadError, load, quarter_end  # noqa: E402
from osfi_pc2.query import QueryError, connect, run  # noqa: E402

needs_db = pytest.mark.skipif(not data_path().exists(), reason="load the OSFI CSV first")

HEADER = ["Fiscal Year/Année fiscale", "Fiscal Quarter", "Trimestre fiscal", "Id", "Total P&C Companies/FIs",
          "Total Sociétés", "Industry Group", "Groupe Sectoriel", "Return/Relevé", "Return Title", "Titre du relevé",
          "Data Point Address/Adresse", "Data Point Address Label", "Libellé", "FI Inactive Date/Date", "Measure Value/Valeur"]


def rows():
    out = []
    for q in ("Q2 - 2026", "Q3 - 2026"):
        for i, n in (("1000012", "Total Canadian Property & Casualty"), ("1000013", "Total Foreign Property & Casualty"), ("5", "Test Co")):
            for code in ("P400801005", "P400801035", "P400889905", "P400889935"):
                g = "Foreign Property & Casualty" if "Foreign" in n else "Canadian Property & Casualty"
                out.append(["2026", q, "T", i, n, n, g, g, "PC2", "t", "t", code, "PC2: x", "x", "9999-12-31", "10.50"])
    # Balance sheets come last, so the positions used below stay the same. Rows 24 to 29, then a foreign row and a prior-period row.
    for i, n in (("1000012", "Total Canadian Property & Casualty"), ("5", "Test Co")):
        out += [bs_row(i, n, "P92101401"), bs_row(i, n, "P92108901"), *(bs_row(i, n, c) for c in EQUITY_SIDE)]
    out.append(bs_row("1000013", "Total Foreign Property & Casualty", "P92108901", "7", "Foreign Property & Casualty"))
    out.append(bs_row("5", "Test Co", "P92108903", "7"))
    # Income statement, rows 40 on: C$10 thousand of revenue by Q2 and 25 by Q3
    for q, v in (("Q2 - 2026", "10"), ("Q3 - 2026", "25")):
        for i, n in (("1000012", "Total Canadian Property & Casualty"), ("5", "Test Co")):
            out += [[r[0], q, *r[2:]] for r in (bs_row(i, n, c, v) for c in PROFIT)]
    return out


PROFIT = [f"P9222{r}01" for r in ("010", "099", "199", "440", "510", "999")] + ["P92423901"]
EQUITY_SIDE = ["P921151001", "P921159901", "P921169901", "P921179901", "P921199901"]


def bs_row(i, n, code, value="10.50", group="Canadian Property & Casualty"):
    return ["2026", "Q3 - 2026", "T", i, n, n, group, group, "PC2", "t", "t", code, "PC2: y", "y", "9999-12-31", value]


def make(tmp_path, data, header=HEADER):
    p = tmp_path / "in.csv"
    with p.open("w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f, quoting=csv.QUOTE_ALL).writerows([header, *data])
    return p


def do_load(tmp_path, data, header=HEADER, n=68, figs=()):
    return load(make(tmp_path, data, header), tmp_path / "out" / "x.duckdb", expected_rows=n, check_figures=figs,
                expected_quarters=["Q2 - 2026", "Q3 - 2026"])


# ---- loader

def test_good_load_then_loads_once(tmp_path):
    assert "All checks passed" in do_load(tmp_path, rows())
    assert "Already loaded" in do_load(tmp_path, rows())
    assert quarter_end("Q1 - 2023") == "2023-03-31" and quarter_end("Q4 - 2025") == "2025-12-31"
    assert [p.name for p in (tmp_path / "out").iterdir()] == ["x.duckdb"]


def change(i, col, val):
    def f(d):
        d[i][col] = val
    return f


@pytest.mark.parametrize("edit, message", [
    (lambda d: d.pop(), "Expected 68 rows"),
    (change(0, 15, "abc"), "not numbers"),
    (change(0, 14, ""), "inactive dates"),
    (change(8, 11, "P400801035"), "more than once"),
    (change(0, 1, "Q1 - 2026"), "Expected quarters"),
    (change(0, 4, "Someone else"), "should be"),
    (change(8, 3, "1000014"), "not handled"),
    (change(0, 11, "P400877705"), "Unknown page 40.08 line"),
    (change(9, 15, "99"), "do not"),
    (change(0, 12, "PC2: something else"), "different labels"),
    (change(40, 11, "P922277701"), "Unknown income statement line"),
    (change(40, 15, "99"), "income statement totals do not equal their parts"),
    (lambda d: [change(i, 15, "99")(d) for i in range(47, 54)], "income statement total is not the sum"),
    (change(24, 11, "P92107701"), "Unknown balance sheet line"),
    (change(24, 15, "99"), "do not equal their parts"),
    (lambda d: [change(i, 15, "99")(d) for i in (31, 32)], "do not equal their parts"),
    (lambda d: [change(i, 15, "99")(d) for i in range(31, 38)], "not the sum of the companies"),
])
def test_bad_load_stops_and_cleans_up(tmp_path, edit, message):
    data = rows()
    edit(data)
    with pytest.raises(LoadError, match=message):
        do_load(tmp_path, data)
    assert list((tmp_path / "out").iterdir()) == []


def test_wrong_check_figure_and_wrong_header(tmp_path):
    with pytest.raises(LoadError, match="Check figure"):
        do_load(tmp_path, rows(), figs=[("Q2 - 2026", "1000012", "P400801005", Decimal("1"))])
    with pytest.raises(LoadError, match="columns"):
        do_load(tmp_path, rows(), header=["zzz", *HEADER[1:]])


def test_renamed_company_keeps_one_name(tmp_path):
    data = rows()
    for r in data[8:12]:
        r[4] = "Old Name Co"
    do_load(tmp_path, data)
    with connect(tmp_path / "out" / "x.duckdb") as c:
        got = c.execute("SELECT DISTINCT quarter, company_name, reported_name FROM company_investments ORDER BY 1").fetchall()
    assert got == [("Q2 2026", "Test Co", "Old Name Co"), ("Q3 2026", "Test Co", "Test Co")]


def test_misleading_label_is_flagged():
    d = describe("P400811005", "PC2: Bonds and Debentures, Government - Federal, Below Investment Grade, FVTPL")
    assert d["credit_grade"] == "Investment grade" and d["label_note"]
    assert describe("P400811505", "x, Below Investment Grade")["label_note"] is None


# ---- real data and the SQL guard

@pytest.fixture
def con():
    c = connect()
    yield c
    c.close()


@needs_db
def test_known_figures_and_dates(con):
    r = run(con, "SELECT quarter, value_thousands FROM industry_totals WHERE total_id='1000012' AND code='P400801005' AND quarter LIKE '%2026' AND quarter <> 'Q1 2026' ORDER BY 1")
    assert r.rows == [("Q2 2026", Decimal("1511336.85")), ("Q3 2026", Decimal("1549409.41"))]
    ends = run(con, "SELECT DISTINCT quarter, quarter_end FROM company_investments ORDER BY 2").rows
    assert len(ends) == 15 and (ends[0][0], str(ends[0][1])) == ("Q1 2023", "2023-03-31") and ends[-1][0] == "Q3 2026"
    assert str(run(con, "SELECT DISTINCT inactive_date FROM company_investments").rows[0][0]) == "9999-12-31"
    assert run(con, "SELECT count(*) FROM company_investments WHERE company_id LIKE '10000%'").rows == [(0,)]


@needs_db
@pytest.mark.parametrize("sql", [
    "DROP TABLE line_items", "SELECT 1; SELECT 2", "SELECT * FROM read_csv('a.csv')", "SELECT * FROM 'a.csv'",
    "SELECT * FROM load_info", "SELECT * FROM information_schema.tables", "SELECT * FROM duckdb_settings()",
    "COPY line_items TO 'x.csv'", "ATTACH 'x.db'", "SELECT * FROM read_text('a')", "INSERT INTO line_items SELECT * FROM line_items",
    "SELECT (SELECT count(*) FROM load_info)", "SET threads=1", "", "not sql"])
def test_unsafe_sql_is_refused(con, sql):
    with pytest.raises(QueryError):
        run(con, sql)


@needs_db
def test_cap_timeout_and_warning(con):
    r = run(con, "SELECT * FROM company_investments;")
    assert len(r.rows) == ROW_CAP and r.truncated
    with pytest.raises(QueryError, match="longer than"):
        run(con, "SELECT * FROM range(100000000000) a, range(1000000) b ORDER BY 1 DESC", timeout=1)
    s = "SELECT {} sum(value_thousands) FROM company_investments WHERE code='P400889935' {}"
    assert run(con, s.format("", "")).warning
    assert not run(con, s.format("company_name,", "GROUP BY 1")).warning
    assert not run(con, s.format("", "AND company_group='Foreign'")).warning


# ---- Claude loop, with a stand-in for the API

class FakeClient:
    def __init__(self, *turns):
        self.turns, self.calls, self.messages = list(turns), [], self

    def create(self, **kw):
        self.calls.append({**kw, "messages": list(kw["messages"])})
        stop, *blocks = self.turns.pop(0) if len(self.turns) > 1 else self.turns[0]
        return NS(stop_reason=stop, content=blocks,
                  usage=NS(input_tokens=1000, output_tokens=100, cache_read_input_tokens=None, cache_creation_input_tokens=0))


def sql_call(sql, i="t1"):
    return NS(type="tool_use", id=i, name="run_sql", input={"sql": sql})


GOOD = "SELECT value_thousands FROM industry_totals WHERE code='P400889935' AND quarter='Q3 2026' AND total_id='1000012'"
DONE = ("end_turn", NS(type="text", text="C$82.6 billion"))


@needs_db
def test_loop_recovers_from_bad_sql_and_keeps_every_query(con):
    c = FakeClient(("tool_use", sql_call("SELECT nope FROM industry_totals")), ("tool_use", sql_call(GOOD), sql_call(GOOD, "t2")), DONE)
    a = agent.ask(c, con, "q")
    assert a.text == "C$82.6 billion" and a.problem is None
    assert [bool(q.error) for q in a.queries] == [True, False, False]
    assert c.calls[0]["model"] == "claude-haiku-5-5"
    assert c.calls[1]["messages"][-1]["content"][0]["is_error"]
    assert [b["tool_use_id"] for b in c.calls[2]["messages"][-1]["content"]] == ["t1", "t2"]
    assert a.cost_usd == pytest.approx(3 * (1000 * 0.10 + 100 * 0.50) / 1e6)


@needs_db
def test_quarters_are_ranked_for_claude(con):
    sql = "SELECT quarter, value_thousands FROM industry_totals WHERE total_id='1000012' AND code='P400801035' {} ORDER BY quarter_end"
    ranked = json.loads(agent._tool_text(run(con, sql.format(""))))["quarters_highest_to_lowest"]["value_thousands"]
    assert len(ranked) == 15 and ranked[:2] == ["Q4 2025", "Q3 2025"] and ranked[-1] == "Q1 2025"
    assert "quarters_highest_to_lowest" not in agent._tool_text(run(con, GOOD))
    several = run(con, "SELECT quarter, value_thousands FROM company_investments WHERE code='P400889935' AND company_id IN ('27906','27896')")
    assert "quarters_highest_to_lowest" not in agent._tool_text(several)


@needs_db
def test_long_results_are_numbered_for_claude(con):
    sql = "SELECT company_name FROM company_investments WHERE code = 'P400889935' AND quarter = 'Q3 2026' ORDER BY value_thousands DESC LIMIT {}"
    long, short = (json.loads(agent._tool_text(run(con, sql.format(n)))) for n in (6, 5))
    assert long["columns"][0] == "#" and [r[0] for r in long["rows"]] == [1, 2, 3, 4, 5, 6]
    assert short["columns"] == ["company_name"]


@needs_db
def test_claude_is_told_only_when_no_period_is_named(con):
    for question, told in [("Which five Canadian insurers are largest?", True), ("Largest insurers in Q3 2026?", False),
                           ("How have bonds changed over time?", False)]:
        client = FakeClient(DONE)
        agent.ask(client, con, question)
        assert ("names no period" in client.calls[0]["messages"][0]["content"]) == told


@needs_db
def test_loop_flags_problems(con):
    assert "No query ran" in agent.ask(FakeClient(DONE), con, "q").problem
    assert "refusal" in agent.ask(FakeClient(("refusal",)), con, "q").problem
    assert "Stopped after" in agent.ask(FakeClient(("tool_use", sql_call(GOOD))), con, "q").problem


# ---- figures that no query returned

def test_unsupported_figures():
    q = [NS(error=None, columns=["value_thousands", "pct"], rows=[(Decimal("82648577.31"), 76.04), (Decimal("770528"), None)])]
    for ok in ("C$82.65 billion (82,648,577.31 thousand)", "$82,648.6 million", "76.0% in Q3 2026", "C$770.5 million", "16 companies, ID 27882"):
        assert unsupported(ok, q) == [], ok
    assert unsupported("about $1.79 billion", q) == ["$1.79 billion"]
    assert unsupported("$82.65 million", q) == ["$82.65 million"]
    assert unsupported("| C$ millions |\n|---|\n| 82,648.6 |", q) == []
    assert unsupported("| 1,785.3 |", q) == ["1,785.3"]
    assert unsupported("up 2.5%", q) == ["2.5%"]
    assert unsupported("None is above $5 billion", q, "Which hold over $5 billion?") == []
    failed = [NS(error="x", columns=["a"], rows=[])]
    assert unsupported("$82.65 billion", failed) == ["$82.65 billion"]


# ---- grading and questions

def test_number_matching():
    want = 82648577.31
    for ok in ("82,648,577.31", "C$82.65 billion", "$82.6B", "C$82,648.6 million"):
        assert number_in_text(want, ok), ok
    for bad in ("82.7 billion", "80.39 billion", "C$83 billion-ish 2026", "82.65 million"):
        assert not number_in_text(want, bad), bad
    assert number_in_text(76.04, "76.0%") and not number_in_text(76.04, "77%")
    assert number_in_text(0.14, "0.139%") and not number_in_text(0.14, "0.13%") and not number_in_text(0.14, "0.149%")


def test_grading():
    a = lambda t, p=None: NS(text=t, problem=p)
    assert grade(["A Co", 5000.0], a("A Co held $5,000 thousand"))[0]
    assert not grade(["A Co", "B Co"], a("B Co then A Co"))[0]
    assert grade([], a("That is not in this data."))[0]
    assert not grade([], a("It was $5 million, not more."))[0]


@needs_db
def test_expected_answers_agree_with_app_database(con):
    """The answers came from the raw CSV. Recompute a few from the app's tables."""
    q = {x["id"]: x["expected"] for x in json.loads((ROOT / "evals/questions.json").read_text("utf-8"))}
    assert len(q) == 24
    one = lambda s: float(run(con, s).rows[0][0])
    trend = "SELECT value_thousands FROM industry_totals WHERE total_id='1000012' AND code='P400889935' ORDER BY quarter_end"
    assert [float(r[0]) for r in run(con, trend).rows] == q[16]
    assert one("SELECT value_thousands FROM company_investments WHERE company_name='Definity Insurance Company of Canada' "
               "AND quarter='Q4 2024' AND code='P400889935'") == q[19][0]
    w = "quarter='Q3 2026' AND company_group='Canadian'"
    assert one(GOOD) == q[1][0]
    assert one(f"SELECT sum(value_thousands) FROM industry_totals WHERE {w} AND credit_grade='Below investment grade' AND measure='Balance sheet value'") == q[9][0]
    assert one("SELECT count(*) FROM company_investments WHERE quarter='Q3 2026' AND code='P400889935'") == q[10][0]
    assert one(f"SELECT (SELECT sum(value_thousands) FROM company_investments WHERE {w} AND code='P400889935') - ({GOOD})") == pytest.approx(q[14][0])


@needs_db
def test_all_quarters_table_matches_the_data(con):
    ids = choices(con)
    assert list(ids)[:2] == ["1000012", "1000013"] and len(ids) == len(set(ids.values()))
    assert next(iter(measures(con, "1000012"))) == "35"
    cells = 0
    for i in ids:
        for col in measures(con, i):
            t = by_quarter(con, i, col)
            assert len(t.columns) == 17 and t["Line"].is_unique
            cells += int(t.iloc[:, 2:].notna().sum().sum())
    facts = con.execute("SELECT (SELECT count(*) FROM company_investments) + (SELECT count(*) FROM industry_totals)").fetchone()[0]
    assert cells == facts
    total = by_quarter(con, "1000012").set_index("Line").loc["Total investments"]
    assert total["Q1 2023"] == 58887085 and total["Q3 2026"] == 82648577.31


def test_grading_accepts_osfis_way_of_writing_a_quarter():
    from types import SimpleNamespace
    for text in ("Q4 - 2025: 3,024,019.6", "Q4 2025: 3,024,019.6"):
        assert grade(["Q4 2025", 3024019.6], SimpleNamespace(text=text, problem=None))[0]
    assert not grade(["Q4 2025", 3024019.6], SimpleNamespace(text="Q3 - 2025: 3,024,019.6", problem=None))[0]


# ---- income statement

def test_one_quarter_alone_is_a_subtraction(tmp_path):
    data = rows()
    late = ["2026", "Q3 - 2026", "T", "6", "Late Co", "Late Co", "Canadian Property & Casualty", "Canadian Property & Casualty", *data[0][8:]]
    data += [[*late[:11], c, "PC2: y", "y", "9999-12-31", "0"] for c in PROFIT]     # filed Q3 but not Q2
    data += [[*r[:15], "0"] for r in data if r[3] == "5" and r[11] == "P922209901" for r in [[*r[:11], "P922222001", *r[12:]]] if r[1] == "Q3 - 2026"]
    do_load(tmp_path, data, n=68 + 7 + 1)
    with connect(tmp_path / "out" / "x.duckdb") as c:
        got = c.execute("SELECT quarter, company_id, year_to_date_thousands::INT, quarter_only_thousands::INT FROM company_income_statement "
                        "WHERE line = 'Net income (loss)' ORDER BY ALL").fetchall()
        blank_before = c.execute("SELECT quarter_only_thousands::INT FROM company_income_statement WHERE code = 'P922222001'").fetchall()
    # Q2 has no Q1 filing before it in this file, so only Q3 can be worked out, and not for the company that didn't file Q2
    assert got == [("Q2 2026", "5", 10, None), ("Q3 2026", "5", 25, 15), ("Q3 2026", "6", 0, None)]
    assert blank_before == [(0,)]


@needs_db
def test_quarters_alone_add_up_to_the_year(con):
    q = """SELECT count(*), count(*) FILTER (abs(y - s) > 0.01) FROM (SELECT code, year(quarter_end), sum(quarter_only_thousands) s,
        max(year_to_date_thousands) FILTER (quarter LIKE 'Q4%') y FROM industry_income_statement WHERE level IN ('total', 'subtotal') AND year(quarter_end) < 2026 GROUP BY 1, 2)"""
    n, off = con.execute(q).fetchone()
    assert n == 30 and off == 0   # ten totals and subtotals, three full years


@needs_db
def test_income_warnings(con):
    s = "SELECT quarter, {} FROM industry_income_statement WHERE code='P922299901' AND quarter IN ({}) GROUP BY quarter"
    assert "filing errors" in run(con, s.format("max(quarter_only_thousands)", "'Q2 2024'")).warning
    assert run(con, s.format("max(quarter_only_thousands)", "'Q3 2024'")).warning is None
    added = "SELECT sum({}) FROM company_income_statement WHERE company_id='27906' AND code='P922299901' AND quarter IN ({})"
    assert "never add" in run(con, added.format("year_to_date_thousands", "'Q1 2025','Q2 2025'")).warning
    assert run(con, added.format("quarter_only_thousands", "'Q1 2025','Q2 2025'")).warning is None
    assert run(con, added.format("year_to_date_thousands", "'Q2 2025'")).warning is None


@needs_db
def test_industry_comparisons_across_a_break_are_flagged(con):
    s = "SELECT quarter, value_thousands FROM industry_totals WHERE total_id='{}' AND code='P400827935' AND quarter IN ({})"
    both = run(con, s.format("1000012", "'Q3 2023','Q3 2026'")).warning
    assert "crosses Q1 2024" in both and "crosses Q4 2025" in both
    assert run(con, s.format("1000012", "'Q2 2026','Q3 2026'")).warning is None
    assert run(con, s.format("1000013", "'Q3 2023','Q3 2026'")).warning is None      # foreign insurers have neither break
    by_date = run(con, "SELECT max(value_thousands) FROM industry_totals WHERE total_id='1000012' AND code='P400827935' AND quarter_end IN (DATE '2025-09-30', DATE '2026-09-30')")
    assert "crosses Q4 2025" in by_date.warning and "crosses Q1 2024" not in by_date.warning
    revenue = "SELECT quarter, year_to_date_thousands FROM industry_income_statement WHERE code='P922209901' AND quarter IN ('Q1 2024','Q1 2025')"
    assert "not real" in run(con, revenue).warning


@needs_db
def test_income_answers_agree_with_app_database(con):
    q = {x["id"]: x["expected"] for x in json.loads((ROOT / "evals/income_questions.json").read_text("utf-8"))}
    q[15] = json.loads((ROOT / "evals/questions.json").read_text("utf-8"))[14]["expected"]
    assert sorted(q) == [15, *range(45, 55)]
    flat = lambda s: [x if isinstance(x, str) else pytest.approx(float(x), abs=0.006) for row in run(con, s).rows for x in row]
    pick = lambda line, amount: f"max({amount}_thousands) FILTER (line='{line}')"
    ytd, alone = "year_to_date", "quarter_only"
    co, ind, w = "company_income_statement", "industry_income_statement", "quarter='Q3 2026'"
    ni, rev, isr = "Net income (loss)", "Total insurance revenue", "Insurance service result"
    assert flat(f"SELECT {pick('Investment return', alone)}, {pick('Net investment income other than interest revenue', alone)} FROM {ind} WHERE {w}") == q[15]
    assert flat(f"SELECT {pick(rev, ytd)}, {pick(ni, ytd)} FROM {ind} WHERE {w}") == q[45]
    both = "quarter IN ('Q3 2025','Q3 2026') GROUP BY quarter_end ORDER BY quarter_end DESC"
    assert flat(f"SELECT {pick(ni, alone)} FROM {co} WHERE company_id='27906' AND {both}") == q[46]
    year = "(SELECT sum(quarter_only_thousands) FROM industry_income_statement WHERE line='Total insurance revenue' AND year(quarter_end)={})"
    assert flat(f"SELECT {year.format(2025)}-{year.format(2024)}, 100*({year.format(2025)}/{year.format(2024)}-1)") == q[47]
    assert flat(f"SELECT company_name, year_to_date_thousands FROM {co} WHERE {w} AND line='{ni}' ORDER BY 2 DESC LIMIT 5") == q[48]
    assert flat(f"SELECT company_name, 100*{pick(isr, ytd)}/{pick(rev, ytd)} s FROM {co} WHERE {w} AND company_name IN ('Aviva Insurance Company of Canada',"
                "'Intact Insurance Company','The Wawanesa Mutual Insurance Company') GROUP BY 1 ORDER BY s DESC") == q[49]
    assert flat(f"SELECT quarter, quarter_only_thousands FROM {ind} WHERE line='{ni}' AND quarter LIKE '%2025' ORDER BY 2 DESC LIMIT 1") == q[50]
    assert flat(f"SELECT {pick('Investment return', alone)} FROM {ind} WHERE {both}") == q[51]
    assert flat(f"SELECT year_to_date_thousands, (SELECT value_thousands FROM company_balance_sheet WHERE company_id='27882' AND {w} AND line='Total equity') "
                f"FROM {co} WHERE company_id='27882' AND {w} AND line='{ni}'") == q[52]
    assert flat(f"SELECT {pick(rev, ytd)} FROM {ind} WHERE quarter IN ('Q1 2024','Q1 2025') GROUP BY quarter_end ORDER BY quarter_end") == q[53]
    assert flat(f"SELECT count(*) FROM {co} WHERE {w} AND line='{ni}' AND year_to_date_thousands < 0") == q[54]


@needs_db
def test_income_table_matches_the_data(con):
    cells = 0
    for i in balance_choices(con):
        t = income_by_quarter(con, i, "year_to_date_thousands")
        assert t.empty or t["Line"].is_unique
        cells += int(t.iloc[:, 3:].notna().sum().sum())
    assert cells == con.execute("SELECT (SELECT count(*) FROM company_income_statement) + (SELECT count(*) FROM industry_income_statement)").fetchone()[0]


# ---- balance sheet

@needs_db
def test_balance_sheet_is_canadian_and_warns_about_q1_2024(con):
    assert run(con, "SELECT DISTINCT company_group FROM company_balance_sheet UNION SELECT DISTINCT company_group FROM industry_balance_sheet").rows == [("Canadian",)]
    assert run(con, "SELECT DISTINCT total_id FROM industry_balance_sheet").rows == [("1000012",)]
    s = "SELECT quarter, value_thousands FROM industry_balance_sheet WHERE code='P92108901' {} ORDER BY quarter_end"
    assert "TD Direct" in run(con, s.format("")).warning and "TD Direct" in run(con, s.format("AND quarter='Q1 2024'")).warning
    r = run(con, s.format("AND quarter='Q3 2026'"))
    assert r.rows == [("Q3 2026", Decimal("134318975.55"))] and r.warning is None
    added = run(con, "SELECT sum(value_thousands) FROM company_balance_sheet WHERE code='P92108901' AND quarter='Q3 2026'")
    assert "inside its parent" in added.warning and "40.08" not in added.warning
    # Page 40.08 doesn't have the Q1 2024 repeat, so it must not get this warning
    assert run(con, "SELECT value_thousands FROM industry_totals WHERE code='P400889935' AND quarter='Q1 2024'").warning is None


@needs_db
def test_balance_answers_agree_with_app_database(con):
    q = {x["id"]: x["expected"] for x in json.loads((ROOT / "evals/balance_questions.json").read_text("utf-8"))}
    assert list(q) == list(range(35, 45)) and q[44] == []
    flat = lambda s: [x if isinstance(x, str) else pytest.approx(float(x), abs=0.006) for row in run(con, s).rows for x in row]
    w, ta = "quarter='Q3 2026'", "line='Total assets'"
    part = "100*max(value_thousands) FILTER (line='{}')/max(value_thousands) FILTER (line='{}')"
    assert flat(f"SELECT value_thousands FROM industry_balance_sheet WHERE {w} AND line IN ('Total assets','Total liabilities','Total equity') ORDER BY code") == q[35]
    assert flat(f"SELECT company_name, value_thousands FROM company_balance_sheet WHERE {w} AND {ta} ORDER BY 2 DESC LIMIT 5") == q[36]
    intact = "(SELECT value_thousands FROM company_balance_sheet WHERE company_id='27906' AND line='Total equity' AND quarter='{}')"
    now, then = intact.format("Q3 2026"), intact.format("Q3 2025")
    assert flat(f"SELECT {now}-{then}, 100*({now}/{then}-1)") == q[37]
    assert flat(f"SELECT company_name, {part.format('Total equity', 'Total assets')} s FROM company_balance_sheet WHERE {w} AND company_id IN "
                "(SELECT company_id FROM company_balance_sheet WHERE company_name IN ('Aviva Insurance Company of Canada','Intact Insurance Company',"
                "'The Wawanesa Mutual Insurance Company')) GROUP BY 1 ORDER BY s DESC") == q[38]
    top = run(con, f"SELECT line, value_thousands FROM industry_balance_sheet WHERE {w} AND section='Assets' AND level='component' ORDER BY 2 DESC LIMIT 2").rows
    assert top[0][0] == "Investments" and top[1][0] == "Reinsurance contract held assets" and [float(top[1][1])] == q[39]
    assert flat(f"SELECT {part.format('Insurance contract liabilities', 'Total liabilities')} FROM industry_balance_sheet WHERE {w}") == q[40]
    assert flat(f"SELECT company_name, value_thousands FROM company_balance_sheet WHERE {w} AND line='Goodwill' ORDER BY 2 DESC LIMIT 1") == q[41]
    assert flat(f"SELECT value_thousands FROM industry_balance_sheet WHERE {ta} AND quarter IN ('Q4 2023','Q1 2024') ORDER BY quarter_end") == q[42]
    assert flat(f"SELECT {part.format('Equity accounted investees', 'Total assets')} FROM company_balance_sheet WHERE {w} AND company_name='Definity Insurance Company'") == q[43]


@needs_db
def test_balance_table_matches_the_data(con):
    ids = balance_choices(con)
    assert next(iter(ids)) == "1000012" and "1000013" not in ids
    cells = 0
    for i in ids:
        t = balance_by_quarter(con, i)
        assert len(t.columns) == 18 and t["Line"].is_unique
        cells += int(t.iloc[:, 3:].notna().sum().sum())
    assert cells == con.execute("SELECT (SELECT count(*) FROM company_balance_sheet) + (SELECT count(*) FROM industry_balance_sheet)").fetchone()[0]


@needs_db
def test_claude_gets_every_code_once(con):
    prompt = agent.system_prompt(con)
    codes = [r[0] for r in con.execute("SELECT code FROM line_items UNION ALL SELECT code FROM balance_sheet_lines UNION ALL SELECT code FROM income_statement_lines").fetchall()]
    assert all(prompt.count(f"\n{c} | ") == 1 for c in codes)


@needs_db
def test_definitions_page_is_up_to_date(con):
    from osfi_pc2.definitions import PAGE_PATH, build
    assert PAGE_PATH.read_text("utf-8") == build(con), "Run python -m osfi_pc2.definitions"


# ---- the published copy of the data

def test_published_data_is_the_checked_file():
    from osfi_pc2.load import CHECKED_MD5
    con = connect(PUBLISHED_PATH)
    assert con.execute("SELECT source_md5 FROM load_info").fetchone()[0] == CHECKED_MD5
    if not DB_PATH.exists():
        return
    mine = connect(DB_PATH)
    tables = "SELECT table_name FROM information_schema.tables WHERE table_name <> 'load_info' ORDER BY 1"
    assert mine.execute(tables).fetchall() == con.execute(tables).fetchall()
    for (t,) in mine.execute(tables).fetchall():
        total = f"SELECT count(*), sum(hash(t)::HUGEINT) FROM {t} t"
        assert mine.execute(total).fetchone() == con.execute(total).fetchone(), f"{t} differs. Copy data/pc2.duckdb to published/pc2.duckdb"


# ---- download, from a small web server on this computer

@pytest.fixture
def portal(tmp_path):
    """Serves a small CSV the way the portal does. .drops = how many times to cut the connection halfway, .ranges = what was asked for."""
    import hashlib
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    body = make(tmp_path, rows()).read_bytes()
    state = NS(drops=0, ranges=[], resume=True, body=body)

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            asked = self.headers.get("Range")
            state.ranges.append(asked)
            start = int(asked[6:-1]) if asked and state.resume else 0
            data = state.body[start:]
            self.send_response(206 if start else 200)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            if state.drops:
                state.drops -= 1
                data = data[:len(data) // 2]
            self.wfile.write(data)

        def log_message(self, *a):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    state.info = dict(url=f"http://127.0.0.1:{server.server_port}/x.csv", size=len(body), md5=hashlib.md5(body).hexdigest(), date="2026-11-23")
    yield state
    server.shutdown()
    server.server_close()


def quiet_fetch(portal, tmp_path, **k):
    from osfi_pc2.fetch import fetch
    options = dict(checked=portal.info["md5"], expected_rows=68, check_figures=(), expected_quarters=["Q2 - 2026", "Q3 - 2026"])
    return fetch(info=portal.info, folder=tmp_path / "dl", db_path=tmp_path / "d.duckdb", say=lambda m: None, **{**options, **k})


def test_fetch_loads_once_and_deletes_the_csv(portal, tmp_path):
    assert "isn't what is loaded" in quiet_fetch(portal, tmp_path, check=True) and not portal.ranges
    assert "Loaded 68 rows" in quiet_fetch(portal, tmp_path)
    assert list((tmp_path / "dl").iterdir()) == []
    assert "nothing was downloaded" in quiet_fetch(portal, tmp_path) and len(portal.ranges) == 1
    assert quiet_fetch(portal, tmp_path, check=True) == "Your data is up to date."


def test_an_interrupted_download_carries_on(portal, tmp_path):
    from osfi_pc2.fetch import download
    portal.drops = 2
    path = download(portal.info, tmp_path / "dl", lambda m: None, wait=0)
    assert path.read_bytes() == portal.body
    assert portal.ranges[0] is None and all(r.startswith("bytes=") for r in portal.ranges[1:]) and len(portal.ranges) == 3
    # A server that ignores the request to carry on sends the whole file again
    path.unlink()
    portal.drops, portal.resume = 1, False
    assert download(portal.info, tmp_path / "dl", lambda m: None, wait=0).read_bytes() == portal.body
    path.unlink()
    portal.drops = 99
    with pytest.raises(LoadError, match="carry on where it stopped"):
        download(portal.info, tmp_path / "dl", lambda m: None, wait=0)


def test_a_damaged_download_is_refused(portal, tmp_path):
    portal.body = portal.body[:-5] + b"wrong"
    with pytest.raises(LoadError, match="checksum"):
        quiet_fetch(portal, tmp_path)
    assert list((tmp_path / "dl").iterdir()) == [] and not (tmp_path / "d.duckdb").exists()


def test_a_newer_file_is_reported_and_not_downloaded(portal, tmp_path):
    assert "hasn't been checked" in quiet_fetch(portal, tmp_path, checked="0" * 32, check=True)
    with pytest.raises(LoadError, match="Nothing was downloaded"):
        quiet_fetch(portal, tmp_path, checked="0" * 32)
    assert portal.ranges == []
    assert "Downloaded" in quiet_fetch(portal, tmp_path, checked="0" * 32, download_only=True) and not (tmp_path / "d.duckdb").exists()


def test_a_gap_in_percentage_points_needs_no_query():
    from decimal import Decimal
    from osfi_pc2.figures import unsupported
    from osfi_pc2.query import Result
    q = [Result("", ["percent"], [[97.9651], [91.3642], [93.3211], [93.7018]]), Result("", ["thousands"], [[Decimal("17819972.46")]])]
    ok = "It was 93.32% at Q3 2026, against 93.70% at Q3 2025, a fall of about 0.4 percentage points."
    assert unsupported(ok, q) == []
    assert unsupported(ok.replace("0.4", "0.6"), q) == ["0.6%"]                        # wrong sum
    assert unsupported(ok.replace("0.4 percentage points", "0.4%"), q) == ["0.4%"]     # a percentage change is a different figure
    assert unsupported("It fell by 0.4 percentage points.", q) == ["0.4%"]             # neither percentage is shown
    assert unsupported("It was 93.32%.\n\nA fall of 0.4 percentage points from 93.70%.", q) == ["0.4%"]
    assert unsupported(ok + "\n\nRevenue fell 0.4%.", q) == ["0.4%"]                    # the same number used for something else
    assert unsupported("It was 93.32%, against 95.70%, a rise of 2.4 percentage points.", q) == ["95.70%", "2.4%"]


# ---- ratios

def test_ratio_wording_is_not_flagged():
    q = NS(error=None, columns=["percent", "caution"], rows=[(17.6426, "Misleading: 77% of this insurer's cash and investments is stakes in affiliates")])
    assert unsupported("The yield is 17.64%, but 77% is stakes in affiliates. Below 100% is a profit.", [q]) == []
    assert unsupported("The yield is 18.9%. It holds 100% in bonds, and 78% in affiliates.", [q]) == ["18.9%", "100%", "78%"]


def test_a_count_of_one_can_be_a_word():
    assert number_in_text(1, "One Canadian insurer was above that level") and not number_in_text(1, "Two insurers were, and no one else")


@needs_db
def test_ratio_answers_agree_with_app_database(con):
    """The expected answers were worked out from the raw CSV by separate SQL."""
    q = {x["id"]: x["expected"] for x in json.loads((ROOT / "evals/ratio_questions.json").read_text("utf-8"))}
    assert list(q) == list(range(55, 65)) and q[64] == []
    flat = lambda s: [x if isinstance(x, str) else pytest.approx(float(x), abs=0.0051) for row in run(con, s).rows for x in row]
    ind = lambda ratio, quarter, period: flat(f"SELECT percent FROM industry_ratios WHERE ratio='{ratio}' AND quarter='{quarter}' AND period='{period}'")
    year, four, op = "year to date", "last four quarters", "Operating combined ratio"
    assert ind("Net insurance service ratio", "Q4 2025", year) + ind("Gross insurance service ratio", "Q4 2025", year) + ind("Reinsurance impact ratio", "Q4 2025", year) == q[55]
    assert ind(op, "Q4 2025", year) + ind("Comprehensive combined ratio", "Q4 2025", year) == q[56]
    co = "SELECT {} FROM company_ratios WHERE ratio='{}' AND quarter='{}' AND period='{}' AND company_name IN ({}) ORDER BY {}"
    peers = "'Aviva Insurance Company of Canada','Intact Insurance Company','The Wawanesa Mutual Insurance Company'"
    assert flat(co.format("company_name, percent", op, "Q3 2026", year, peers, "percent")) == q[57]
    assert ind("Investment yield", "Q3 2026", four) == q[58]
    assert flat(co.format("percent", "Investment yield", "Q4 2025", four, "'Co-operators General Insurance Company','The Wawanesa Mutual Insurance Company'", "company_name")) == q[59]
    assert flat(co.format("percent", "Investment yield", "Q4 2025", four, "'Intact Insurance Company'", "1")) == q[60]
    assert flat(co.format("percent", "Return on equity", "Q3 2026", four, "'Definity Insurance Company'", "1")) == q[61]
    assert ind(op, "Q3 2026", "quarter") + ind(op, "Q3 2025", "quarter") == q[62]
    assert flat(f"SELECT count(*) FROM company_ratios WHERE ratio='{op}' AND quarter='Q4 2025' AND period='{year}' AND denominator_thousands>=1000000 AND percent>100") == q[63]
    new = json.loads((ROOT / "evals/new_questions.json").read_text("utf-8"))[-1]
    assert new["id"] == 34
    assert flat(co.format("percent", op, "Q3 2026", "quarter", "'Aviva Insurance Company of Canada','Intact Insurance Company'", "company_name")) == new["expected"]


@needs_db
def test_ratios_hang_together(con):
    """The parts add up, four quarters equal the sum of each quarter alone, and every caution we expect is there."""
    add = """SELECT count(*), count(*) FILTER (abs(gross + rein - net) > 0.001 OR abs(net + gen - op) > 0.001 OR abs(op + fin - comp) > 0.001) FROM (
        SELECT max(percent) FILTER (ratio LIKE 'Gross%') gross, max(percent) FILTER (ratio LIKE 'Reins%') rein, max(percent) FILTER (ratio LIKE 'Net insurance s%') net,
        max(percent) FILTER (ratio LIKE 'General%') gen, max(percent) FILTER (ratio LIKE 'Operating%') op, max(percent) FILTER (ratio LIKE 'Net insurance f%') fin,
        max(percent) FILTER (ratio LIKE 'Compre%') comp FROM company_ratios WHERE period <> 'last four quarters' OR ratio NOT IN ('Investment yield','Return on equity')
        GROUP BY company_id, quarter, period)"""
    n, off = con.execute(add).fetchone()
    assert n > 2000 and off == 0
    rolling = """SELECT count(*), count(*) FILTER (abs(s - four) > 0.01) FROM (SELECT ratio, numerator_thousands four, (SELECT sum(q.numerator_thousands) FROM industry_ratios q
        WHERE q.period='quarter' AND q.ratio=t.ratio AND q.quarter_end<=t.quarter_end AND q.quarter_end>last_day(t.quarter_end - INTERVAL 12 MONTH)) s
        FROM industry_ratios t WHERE period='last four quarters' AND ratio NOT IN ('Investment yield','Return on equity'))"""
    assert con.execute(rolling).fetchone() == (84, 0)    # seven ratios, twelve quarters
    why = lambda who, quarter, ratio, period: con.execute("SELECT caution FROM company_ratios WHERE company_name=? AND quarter=? AND ratio=? AND period=?",
                                                          [who, quarter, ratio, period]).fetchone()[0]
    assert "77%" in why("Intact Insurance Company", "Q4 2025", "Investment yield", "last four quarters")
    assert why("The Wawanesa Mutual Insurance Company", "Q4 2025", "Investment yield", "last four quarters") is None
    assert "filing errors" in why("TD Direct Insurance Inc.", "Q1 2024", "Operating combined ratio", "quarter")
    flagged = "SELECT quarter FROM industry_ratios WHERE caution IS NOT NULL AND ratio='{}' AND period='{}' ORDER BY quarter_end"
    get = lambda *a: [r[0] for r in con.execute(flagged.format(*a)).fetchall()]
    assert get("Operating combined ratio", "last four quarters") == ["Q1 2024", "Q1 2025"]
    assert get("Investment yield", "last four quarters") == ["Q1 2024", "Q2 2024", "Q3 2024", "Q4 2024", "Q1 2025"]
    assert con.execute("SELECT count(*) FROM company_ratios WHERE caution IS NULL AND abs(percent) > 200 AND ratio NOT IN ('Investment yield','Return on equity')").fetchone()[0] == 0


@needs_db
def test_ratio_warnings(con):
    s = "SELECT company_name, percent{} FROM company_ratios WHERE ratio='Investment yield' AND quarter='Q4 2025'"
    assert "caution" in run(con, s.format("")).warning and run(con, s.format(", caution")).warning is None
    assert run(con, s.format("") + " AND caution IS NULL").warning is None
    assert "averaged" in run(con, "SELECT avg(percent) FROM company_ratios WHERE caution IS NULL AND quarter='Q4 2025'").warning
    both = "SELECT quarter, percent, caution FROM industry_ratios WHERE ratio='Operating combined ratio' AND period='year to date' AND quarter IN ('Q4 2023','Q4 2025')"
    assert "crosses Q1 2024" in run(con, both).warning


@needs_db
def test_ratio_table_matches_the_data(con):
    cells = 0
    for i in balance_choices(con):
        for period in ("quarter", "year to date", "last four quarters"):
            t, _ = ratios_by_quarter(con, i, period)
            assert t.empty or t["Ratio"].is_unique
            cells += int(t.iloc[:, 2:].notna().sum().sum())
    assert cells == con.execute("SELECT (SELECT count(*) FROM company_ratios) + (SELECT count(*) FROM industry_ratios)").fetchone()[0]


@needs_db
def test_comparison_matches_the_ratios(con):
    op, year = "Operating combined ratio", "year to date"
    peers = {"27896": 96.07, "27906": 91.59, "27990": 100.53}
    t, industry, hidden = compare_insurers(con, op, "Q3 2026", year, list(peers), 10**9)      # picked insurers ignore the size filter
    assert list(t["company_id"]) == ["27906", "27896", "27990"] and list(t["Rank"]) == [1, 2, 3] and hidden == 0
    assert [round(x, 2) for x in t["Ratio"]] == [91.59, 96.07, 100.53]
    assert industry[0] == pytest.approx(94.9, abs=0.06) and industry[2] is None
    everyone, _, none = compare_insurers(con, op, "Q4 2025", year)
    big, _, hidden = compare_insurers(con, op, "Q4 2025", year, min_revenue=1_000_000)
    assert none == 0 and len(big) == 16 and hidden == len(everyone) - 16 and big["Revenue (C$ millions)"].min() >= 1000
    # Yield: highest first, and insurers with a warning come last without a rank or a change
    t, _, _ = compare_insurers(con, "Investment yield", "Q4 2025", "last four quarters")
    ok, flagged = t[t["Warning"].isna()], t[t["Warning"].notna()]
    assert ok["Ratio"].is_monotonic_decreasing and ok["Rank"].iloc[0] == 1 and "27906" in set(flagged["company_id"])
    assert flagged["Rank"].isna().all() and flagged["Change (points)"].isna().all() and t["Warning"].notna().is_monotonic_increasing
    # Every ratio, period and quarter lists every insurer exactly once
    seen = 0
    for ratio, period in con.execute("SELECT DISTINCT ratio, period FROM company_ratios").fetchall():
        for q in compare_choices(con, ratio, period)[0]:
            t, _, _ = compare_insurers(con, ratio, q, period)
            assert t["company_id"].is_unique
            seen += len(t)
    assert seen == con.execute("SELECT count(*) FROM company_ratios").fetchone()[0]


# ---- the app itself

@needs_db
def test_app_opens_without_a_key(monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not app.exception
    assert app.sidebar.selectbox[0].value == "claude-haiku-5-5"
    app.text_area[0].set_value("Total investments?")
    app.button[0].click().run()
    assert "API key" in app.warning[0].value


@needs_db
def test_app_table_changes_with_the_company(monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert list(app.dataframe[0].value.columns[2:4]) == ["Q1 2023", "Q2 2023"]
    app.selectbox(key="entity").set_value("27924").run()
    assert not app.exception and "Travelers" in app.info[0].value


@needs_db
def test_app_shows_the_balance_sheet(monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    app.radio(key="source").set_value("Balance sheet").run()
    assert not app.exception and "TD Direct" in app.warning[0].value
    t = app.dataframe[0].value.set_index("Line")
    assert t.loc["Total assets", "Q3 2026"] == 134318975.55
    app.selectbox(key="statement_entity").set_value("27906").run()
    assert not app.exception and not app.warning


@needs_db
def test_app_shows_the_income_statement(monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    app.radio(key="source").set_value("Income statement").run()
    assert not app.exception and "TD General" in app.warning[0].value
    assert app.dataframe[0].value.set_index("Line").loc["Investment return", "Q3 2026"] == pytest.approx(68786.25)
    app.selectbox(key="amount").set_value("year_to_date_thousands").run()
    assert app.dataframe[0].value.set_index("Line").loc["Investment return", "Q3 2026"] == 2366864.11


@needs_db
def test_app_shows_the_ratios(monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    app.radio(key="source").set_value("Ratios").run()
    assert not app.exception and "filing errors" in app.warning[0].value
    assert app.dataframe[0].value.set_index("Ratio").loc["Operating combined ratio", "Q3 2026"] == pytest.approx(93.3211)
    app.selectbox(key="statement_entity").set_value("27906").run()
    assert not app.exception and "stakes in affiliates" in app.warning[0].value
    app.selectbox(key="ratio_period").set_value("quarter").run()
    assert not app.exception and len(app.dataframe[0].value) == 7


@needs_db
def test_app_compares_insurers(monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    table = lambda: app.tabs[2].dataframe[0].value
    assert not app.exception and app.tabs[2].metric[0].value == "93.3%"
    assert table()["Ratio"].is_monotonic_increasing and table()["Revenue (C$ millions)"].min() >= 100
    app.multiselect(key="compare_insurers").set_value(["27906", "27990"]).run()
    assert not app.exception and list(table()["Insurer"]) == ["Intact Insurance Company", "The Wawanesa Mutual Insurance Company"]
    app.selectbox(key="compare_ratio").set_value("Investment yield").run()
    assert not app.exception and "stakes in affiliates" in table()["Warning"].iloc[1]
    assert "Intact Insurance Company: Misleading" in app.tabs[2].warning[0].value
    assert all(x == round(x) for x in table()["Average balance (C$ millions)"])
    app.selectbox(key="compare_ratio").set_value("Gross insurance service ratio").run()
    app.selectbox(key="compare_period").set_value("quarter").run()
    app.selectbox(key="compare_quarter_False_quarter").set_value("Q1 2024").run()
    assert not app.exception and "filing errors" in app.tabs[2].warning[0].value


@needs_db
def test_app_asks_for_a_reload_when_the_data_is_old(monkeypatch, tmp_path):
    import duckdb
    from streamlit.testing.v1 import AppTest

    from osfi_pc2 import config
    old = tmp_path / "old.duckdb"
    duckdb.connect(str(old)).close()
    monkeypatch.setattr(config, "DB_PATH", old)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not app.exception and "older version" in app.error[0].value


def test_app_web_version(monkeypatch):
    """It uses the published data and never a key set on the server."""
    from streamlit.testing.v1 import AppTest

    from osfi_pc2 import config
    monkeypatch.setenv("OSFI_PC2_WEB", "1")      # also makes pytest undo what the starting file sets
    monkeypatch.setenv("ANTHROPIC_API_KEY", "not-a-real-key")
    monkeypatch.setattr(config, "DB_PATH", ROOT / "missing.duckdb")
    app = AppTest.from_file(str(ROOT / "web" / "streamlit_app.py"), default_timeout=30).run()
    assert not app.exception and not app.sidebar.success and app.sidebar.text_input[0].value == ""
    assert app.tabs[2].metric[0].value == "93.3%"
    app.text_area[0].set_value("Total investments?")
    app.button[0].click().run()
    assert "API key" in app.warning[0].value


@needs_db
def test_web_version_survives_an_update_while_running():
    """In a process of its own, because it damages the loaded package on purpose."""
    import subprocess
    code = """
import os
os.environ["OSFI_PC2_WEB"] = "1"
import osfi_pc2.query
del osfi_pc2.query.for_reader   # the server still holds a copy from before this function existed
from streamlit.testing.v1 import AppTest
app = AppTest.from_file(os.path.join(os.getcwd(), "web", "streamlit_app.py"), default_timeout=40).run()
assert not app.exception and len(app.tabs) == 3
"""
    done = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr[-500:]


@needs_db
def test_several_visitors_at_once():
    """Overlapping connections share one database. Each must open, work and stay locked, also after another one closes."""
    from concurrent.futures import ThreadPoolExecutor
    from contextlib import closing
    import duckdb

    def visit(_):
        with closing(connect(PUBLISHED_PATH)) as con:
            for change in ("SET enable_external_access = true", "SET lock_configuration = false"):
                with pytest.raises(duckdb.Error):
                    con.execute(change)
            return len(run(con, GOOD).rows)

    first = connect(PUBLISHED_PATH)
    second = connect(PUBLISHED_PATH)
    first.close()
    assert run(second, GOOD).rows
    with ThreadPoolExecutor(8) as pool:
        assert set(pool.map(visit, range(80))) == {1}
    second.close()
    with ThreadPoolExecutor(8) as pool:                  # now with moments when no connection is open
        assert set(pool.map(visit, range(80))) == {1}


def test_ready_made_answers_still_hold():
    """On the published data, each saved answer passes its check and states no figure its queries don't return."""
    from evals.save_examples import CHOSEN, problem, questions
    from osfi_pc2.config import PUBLISHED_PATH
    from osfi_pc2.examples import load_examples
    saved, asked = load_examples(), questions()
    assert list(saved) == list(CHOSEN.values()) and not {9, 18, 42} & set(CHOSEN)    # those three had a wrong side remark
    with connect(PUBLISHED_PATH) as con:
        for e in saved.values():
            assert e["question"] == asked[e["id"]]["question"]
            assert problem(con, e, asked[e["id"]]["expected"]) is None, e["label"]


@pytest.fixture
def web(monkeypatch):
    """The web version with the owner's key set, a fresh count, and a record of every key and model used."""
    import anthropic
    from streamlit.testing.v1 import AppTest
    from osfi_pc2 import quota
    monkeypatch.setenv("OSFI_PC2_WEB", "1")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setitem(quota._count, "used", 0)
    calls = []

    def client(api_key):
        c = FakeClient(("tool_use", sql_call(GOOD)), DONE)
        create = c.create
        c.create = lambda **kw: calls.append((api_key, kw["model"])) or create(**kw)
        return c

    monkeypatch.setattr(anthropic, "Anthropic", client)

    def visit(key="owner-key"):
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30)
        if key:
            app.secrets["DEMO_API_KEY"] = key
        return app.run()

    def question(app, text="Total investments?"):
        app.text_area[0].set_value(text)
        app.button[0].click().run()
        assert not app.exception
        return " ".join(w.value for w in app.warning)

    return NS(visit=visit, ask=question, calls=calls, quota=quota)


def test_app_free_questions_stop_at_the_visit_limit(web):
    app = web.visit()
    app.sidebar.selectbox[0].set_value("claude-opus-5-6").run()                 # a free question stays on Haiku
    for left in (2, 1, 0):
        assert web.ask(app) == "" and app.code[0].value == GOOD
        assert any(f"left: {left} of 3" in c.value for c in app.caption)
    assert "for this visit" in web.ask(app)
    assert set(web.calls) == {("owner-key", "claude-haiku-5-5")} and len(web.calls) == 6 and web.quota.left_today() == 22
    app.sidebar.text_input[0].set_value("visitor-key").run()                   # their own key has no limit, and isn't counted
    assert web.ask(app) == "" and web.calls[-1] == ("visitor-key", "claude-opus-5-6") and web.quota.left_today() == 22


def test_app_free_questions_stop_at_the_day_limit(web, monkeypatch):
    from datetime import date
    first, second = web.visit(), web.visit()
    web.quota.left_today()
    web.quota._count["used"] = 24
    assert web.ask(first) == ""
    assert "Today's free questions are used up" in web.ask(second) and len(web.calls) == 2
    monkeypatch.setattr(web.quota, "_today", lambda: date(2030, 1, 1))
    assert web.quota.left_today() == 25


def test_app_free_questions_are_off_without_the_owners_key(web, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "not-for-visitors")
    app = web.visit(key=None)
    assert "enter your Anthropic API key" in web.ask(app) and not web.calls
    monkeypatch.delenv("OSFI_PC2_WEB")
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    assert "enter your Anthropic API key" in web.ask(web.visit()) and not web.calls     # the secret counts on the web version only


def test_app_free_question_hides_account_errors(web, monkeypatch):
    import anthropic
    import httpx2
    app = web.visit()

    def refuse(**kw):
        reply = httpx2.Response(400, request=httpx2.Request("POST", "https://example.test"))
        raise anthropic.BadRequestError("workspace spend limit reached, see billing", response=reply, body=None)

    monkeypatch.setattr(anthropic, "Anthropic", lambda api_key: NS(messages=NS(create=refuse)))
    web.ask(app)
    assert "aren't available right now" in app.error[0].value and "billing" not in app.error[0].value and web.quota.left_today() == 24
    assert "under 500 characters" in web.ask(app, "x" * 501) and web.quota.left_today() == 24
    app.sidebar.text_input[0].set_value("visitor-key").run()
    web.ask(app)
    assert "spend limit" in app.error[0].value               # about their own account, so they see the reason


def test_free_questions_never_go_over_when_asked_together(web):
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(16) as pool:
        assert sum(pool.map(lambda _: web.quota.take_one(), range(400))) == 25


@needs_db
def test_app_ready_made_answer_needs_no_key(monkeypatch):
    import anthropic
    from streamlit.testing.v1 import AppTest
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr(anthropic, "Anthropic", lambda **k: pytest.fail("a ready-made answer must not call Claude"))
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    pick = lambda label: app.selectbox(key="example").select(label).run()
    pick("Intact or Aviva?")
    assert not app.exception and not app.warning and "better combined ratio" in app.subheader[0].value
    assert any("Saved answer" in c.value for c in app.caption) and not any("US$" in c.value for c in app.caption) and len(app.code) == 2
    pick("Largest investors")
    assert "five Canadian companies" in app.subheader[0].value
    # Asking your own question closes it, so its answer can't be taken for the new question's
    app.text_area[0].set_value("Total investments?")
    app.button[0].click().run()
    assert not app.exception and "ready-made" in app.warning[0].value and not app.code


@needs_db
def test_app_shows_answer_and_sql(monkeypatch):
    import anthropic
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("ANTHROPIC_API_KEY", "not-a-real-key")
    monkeypatch.setattr(anthropic, "Anthropic", lambda **k: FakeClient(("tool_use", sql_call(GOOD)), DONE))
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    app.text_area[0].set_value("Total investments?")
    app.button[0].click().run()
    assert not app.exception
    assert app.code[0].value == GOOD
    assert any("82.6 billion" in m.value for m in app.markdown)
    assert not app.warning


@needs_db
def test_app_stays_calm_about_a_query_claude_corrected(monkeypatch):
    import anthropic
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("ANTHROPIC_API_KEY", "not-a-real-key")
    bad = "SELECT definition_ratio FROM ratio_definitions"
    monkeypatch.setattr(anthropic, "Anthropic", lambda **k: FakeClient(("tool_use", sql_call(bad)), ("tool_use", sql_call(GOOD)), DONE))
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    app.text_area[0].set_value("Total investments?")
    app.button[0].click().run()
    assert not app.exception and not app.error and not app.warning
    assert any("Query 1 had a mistake" in c.value for c in app.caption) and "definition_ratio" in app.expander[0].text[0].value


@needs_db
def test_app_words_the_caution_warning_for_the_reader(monkeypatch):
    import anthropic
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("ANTHROPIC_API_KEY", "not-a-real-key")
    where = "FROM industry_ratios WHERE ratio = 'Operating combined ratio' AND period = 'quarter' AND quarter IN ('Q3 2025', 'Q3 2026')"
    checked, change = f"SELECT quarter, percent, caution {where}", f"SELECT max(percent) - min(percent) AS change {where}"
    for queries, small in (([checked, change], True), ([change], False)):
        replies = [("tool_use", sql_call(q)) for q in queries]
        monkeypatch.setattr(anthropic, "Anthropic", lambda **k: FakeClient(*replies, DONE))
        app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
        app.text_area[0].set_value("Combined ratio in Q3 2026?")
        app.button[0].click().run()
        shown = " ".join(x.value for x in [*app.caption, *app.warning])
        assert not app.exception and "before you answer" not in shown
        assert any("caution marks" in c.value for c in app.caption) == small
        assert any("read them with care" in w.value for w in app.warning) != small


@needs_db
def test_app_warns_about_a_figure_no_query_returned(monkeypatch):
    import anthropic
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("ANTHROPIC_API_KEY", "not-a-real-key")
    bad = ("end_turn", NS(type="text", text="C$82.6 billion, or $9.99 billion in all"))
    monkeypatch.setattr(anthropic, "Anthropic", lambda **k: FakeClient(("tool_use", sql_call(GOOD)), bad))
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    app.text_area[0].set_value("Total investments?")
    app.button[0].click().run()
    assert not app.exception and "9.99 billion" in app.warning[0].value
