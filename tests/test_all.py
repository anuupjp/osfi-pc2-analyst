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
from osfi_pc2.config import DB_PATH, ROW_CAP  # noqa: E402
from osfi_pc2.dictionary import describe  # noqa: E402
from osfi_pc2.figures import unsupported  # noqa: E402
from osfi_pc2.load import LoadError, load  # noqa: E402
from osfi_pc2.query import QueryError, connect, run  # noqa: E402

needs_db = pytest.mark.skipif(not DB_PATH.exists(), reason="load the OSFI CSV first")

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
    return out


def make(tmp_path, data, header=HEADER):
    p = tmp_path / "in.csv"
    with p.open("w", newline="", encoding="utf-8-sig") as f:
        csv.writer(f, quoting=csv.QUOTE_ALL).writerows([header, *data])
    return p


def do_load(tmp_path, data, header=HEADER, n=24, figs=()):
    return load(make(tmp_path, data, header), tmp_path / "out" / "x.duckdb", expected_rows=n, check_figures=figs)


# ---- loader

def test_good_load_then_loads_once(tmp_path):
    assert "All checks passed" in do_load(tmp_path, rows())
    assert "Already loaded" in do_load(tmp_path, rows())
    assert [p.name for p in (tmp_path / "out").iterdir()] == ["x.duckdb"]


def change(i, col, val):
    def f(d):
        d[i][col] = val
    return f


@pytest.mark.parametrize("edit, message", [
    (lambda d: d.pop(), "Expected 24 rows"),
    (change(0, 15, "abc"), "not numbers"),
    (change(0, 14, ""), "inactive dates"),
    (change(8, 11, "P400801035"), "more than once"),
    (change(0, 1, "Q1 - 2026"), "Expected quarters"),
    (change(0, 4, "Someone else"), "should be"),
    (change(8, 3, "1000014"), "not handled"),
    (change(0, 11, "P400877705"), "Unknown page 40.08 line"),
    (change(9, 15, "99"), "do not"),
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
    r = run(con, "SELECT quarter, value_thousands FROM industry_totals WHERE total_id='1000012' AND code='P400801005' ORDER BY 1")
    assert r.rows == [("Q2 2026", Decimal("1511336.85")), ("Q3 2026", Decimal("1549409.41"))]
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
    assert len(q) == 15
    one = lambda s: float(run(con, s).rows[0][0])
    w = "quarter='Q3 2026' AND company_group='Canadian'"
    assert one(GOOD) == q[1][0]
    assert one(f"SELECT sum(value_thousands) FROM industry_totals WHERE {w} AND credit_grade='Below investment grade' AND measure='Balance sheet value'") == q[9][0]
    assert one("SELECT count(*) FROM company_investments WHERE quarter='Q3 2026' AND code='P400889935'") == q[10][0]
    assert one(f"SELECT (SELECT sum(value_thousands) FROM company_investments WHERE {w} AND code='P400889935') - ({GOOD})") == pytest.approx(q[14][0])


# ---- the app itself

@needs_db
def test_app_opens_without_a_key(monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not app.exception
    assert app.selectbox[0].value == "claude-haiku-5-5"
    app.text_area[0].set_value("Total investments?")
    app.button[0].click().run()
    assert "API key" in app.warning[0].value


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
