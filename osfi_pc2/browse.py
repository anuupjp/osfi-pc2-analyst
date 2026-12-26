"""Every investment, balance sheet or income statement line by quarter for one company or industry total. Uses no Claude calls."""
from .dictionary import COLUMNS

CANADIAN, FOREIGN = "1000012", "1000013"


def choices(con):
    """{id: name}, with OSFI's two industry totals first and then companies by name."""
    totals = con.execute("SELECT DISTINCT total_id, total_name || ' (OSFI total)' FROM industry_totals ORDER BY 1").fetchall()
    companies = con.execute("SELECT DISTINCT company_id, company_name FROM company_investments ORDER BY 2").fetchall()
    return dict(totals + companies)


def measures(con, entity):
    """{column number: description} for the columns this company or total has ever reported, balance sheet value first."""
    table, key = _table(entity)
    found = {r[0] for r in con.execute(f"SELECT DISTINCT right(code, 2) FROM {table} WHERE {key} = ?", [entity]).fetchall()}
    return {c: COLUMNS[c][1] for c in sorted(found, key=lambda c: (c != "35", c))}


def by_quarter(con, entity, column="35"):
    """A table with one row per line and one column per quarter, oldest first, in C$ thousands. None = nothing reported."""
    table, key = _table(entity)
    return con.execute(f"""SELECT concat_ws(' - ', CASE WHEN l.level <> 'memo' THEN l.asset_class ELSE 'Memo' END,
            nullif(l.detail, l.asset_class), l.credit_grade) AS "Line", l.level AS "Type", {_picks(con)}
        FROM {table} t JOIN line_items l USING (code) WHERE t.{key} = ? AND l.col_no = ?
        GROUP BY 1, 2, l.level, l.row_no ORDER BY l.level = 'memo', l.level = 'total', l.row_no""", [entity, column]).df()


def balance_choices(con):
    """{id: name} of everyone with a balance sheet: OSFI's Canadian total, then companies by name."""
    totals = con.execute("SELECT DISTINCT total_id, total_name || ' (OSFI total)' FROM industry_balance_sheet").fetchall()
    return dict(totals + con.execute("SELECT DISTINCT company_id, company_name FROM company_balance_sheet ORDER BY 2").fetchall())


def balance_by_quarter(con, entity):
    """The balance sheet with one row per line and one column per quarter, oldest first, in C$ thousands. None = nothing reported."""
    table, key = ("industry_balance_sheet", "total_id") if entity == CANADIAN else ("company_balance_sheet", "company_id")
    return con.execute(f"""SELECT line AS "Line", section AS "Section", level AS "Type", {_picks(con)}
        FROM {table} t WHERE {key} = ? GROUP BY 1, 2, 3, code ORDER BY code""", [entity]).df()


def income_by_quarter(con, entity, amount="quarter_only_thousands"):
    """The income statement in the same shape. amount is quarter_only_thousands or year_to_date_thousands."""
    assert amount in ("quarter_only_thousands", "year_to_date_thousands")
    table, key = ("industry_income_statement", "total_id") if entity == CANADIAN else ("company_income_statement", "company_id")
    return con.execute(f"""SELECT t.line AS "Line", t.section AS "Section", t.level || ', ' || l.effect AS "Type", {_picks(con, amount)}
        FROM {table} t JOIN income_statement_lines l USING (code) WHERE {key} = ? GROUP BY 1, 2, 3, code ORDER BY code""", [entity]).df()


def ratios_by_quarter(con, entity, period="last four quarters"):
    """(table, cautions): percentages with one row per ratio and one column per quarter, and [(caution, ratios, quarters)] for those to read with care."""
    table, key = ("industry_ratios", "total_id") if entity == CANADIAN else ("company_ratios", "company_id")
    rows = con.execute(f"""SELECT r.ratio AS "Ratio", r.formula AS "Formula", {_picks(con, "percent")} FROM ratio_definitions r
        JOIN {table} t USING (ratio) WHERE t.{key} = ? AND t.period = ? GROUP BY 1, 2, r.position ORDER BY r.position""", [entity, period]).df()
    cautions = con.execute(f"""SELECT caution, string_agg(DISTINCT ratio, ', ' ORDER BY ratio), string_agg(DISTINCT quarter, ', ' ORDER BY quarter)
        FROM {table} WHERE {key} = ? AND period = ? AND caution IS NOT NULL GROUP BY 1 ORDER BY min(quarter_end)""", [entity, period]).fetchall()
    return rows, cautions


def _picks(con, amount="value_thousands"):
    quarters = [r[0] for r in con.execute("SELECT DISTINCT quarter, quarter_end FROM industry_totals ORDER BY quarter_end").fetchall()]
    return ", ".join(f"max(t.{amount}) FILTER (t.quarter = '{q}')::DOUBLE AS \"{q}\"" for q in quarters)


def earlier_names(con, entity):
    return [r[0] for r in con.execute("""SELECT DISTINCT reported_name FROM (
        SELECT company_id, company_name, reported_name FROM company_investments
        UNION SELECT company_id, company_name, reported_name FROM company_balance_sheet)
        WHERE company_id = ? AND reported_name <> company_name""", [entity]).fetchall()]


def _table(entity):
    return ("industry_totals", "total_id") if entity in (CANADIAN, FOREIGN) else ("company_investments", "company_id")
