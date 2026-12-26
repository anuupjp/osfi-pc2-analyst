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


HIGH_IS_FIRST = ("Investment yield", "Return on equity")     # the other ratios are costs, so the lowest comes first


def compare_choices(con, ratio, period):
    """(quarters, newest first, {id: name}) that have this ratio for this period."""
    where = "FROM company_ratios WHERE ratio = ? AND period = ?"
    quarters = [r[0] for r in con.execute(f"SELECT quarter {where} GROUP BY 1 ORDER BY max(quarter_end) DESC", [ratio, period]).fetchall()]
    return quarters, dict(con.execute(f"SELECT DISTINCT company_id, company_name {where} ORDER BY 2", [ratio, period]).fetchall())


def compare_insurers(con, ratio, quarter, period, ids=(), min_revenue=0):
    """(table, industry, hidden): insurers ranked on one ratio, best or lowest cost first.

    ids picks the insurers and overrides min_revenue (C$ thousands). An insurer with a caution is listed last without a rank. A change is left
    blank if either year has a caution. industry is (percent, percent a year earlier, caution, caution a year earlier), or None.
    hidden counts insurers left out by min_revenue.
    """
    order = "DESC" if ratio in HIGH_IS_FIRST else "ASC"
    rows = con.execute(f"""WITH t AS (SELECT n.company_id, n.company_name, n.percent, n.caution, n.denominator_thousands AS bottom,
                r.denominator_thousands AS revenue, b.percent AS before, b.caution AS caution_before
            FROM company_ratios n
            LEFT JOIN company_ratios r ON r.company_id = n.company_id AND r.quarter = n.quarter AND r.period = n.period AND r.ratio = 'Operating combined ratio'
            LEFT JOIN company_ratios b ON b.company_id = n.company_id AND b.period = n.period AND b.ratio = n.ratio
                AND b.quarter_end = last_day(n.quarter_end - INTERVAL 12 MONTH)
            WHERE n.ratio = ? AND n.quarter = ? AND n.period = ?)
        SELECT company_id, CASE WHEN caution IS NULL THEN rank() OVER (PARTITION BY caution IS NULL ORDER BY percent {order}) END AS "Rank",
            company_name AS "Insurer", percent AS "Ratio", before AS "Year earlier",
            CASE WHEN caution IS NULL AND caution_before IS NULL THEN percent - before END AS "Change (points)",
            revenue::DOUBLE / 1000 AS "Revenue (C$ millions)", bottom::DOUBLE / 1000 AS "Average balance (C$ millions)", caution AS "Warning"
        FROM t WHERE CASE WHEN len(?::VARCHAR[]) > 0 THEN list_contains(?::VARCHAR[], company_id) ELSE coalesce(revenue, 0) >= ? END
        ORDER BY caution IS NOT NULL, percent {order}, company_name""", [ratio, quarter, period, list(ids), list(ids), min_revenue]).df()
    rows["Rank"] = rows["Rank"].astype("Int64")
    if ratio not in HIGH_IS_FIRST:
        rows = rows.drop(columns="Average balance (C$ millions)")
    industry = con.execute("""SELECT n.percent, b.percent, n.caution, b.caution FROM industry_ratios n LEFT JOIN industry_ratios b ON b.ratio = n.ratio
        AND b.period = n.period AND b.quarter_end = last_day(n.quarter_end - INTERVAL 12 MONTH) WHERE n.ratio = ? AND n.quarter = ? AND n.period = ?""",
                           [ratio, quarter, period]).fetchone()
    every = con.execute("SELECT count(*) FROM company_ratios WHERE ratio = ? AND quarter = ? AND period = ?", [ratio, quarter, period]).fetchone()[0]
    return rows, industry, 0 if ids else every - len(rows)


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
