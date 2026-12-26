"""Load the OSFI PC2 CSV once into a small DuckDB file.

    python -m osfi_pc2.load "path/to/property_and_casualty_companies_quarterly_pc2.csv"

The source file is only read. The database is built under a temporary name and takes its
final name only after every check passes, so a failed load never leaves a half-built file.
"""
import argparse
import hashlib
import sys
import time
from decimal import Decimal
from pathlib import Path

import duckdb

from .config import DB_PATH
from .dictionary import (AFFILIATES, ASSETS, BALANCE_ROLLUPS, CURRENT, EQUITY, INCOME, INCOME_ROLLUPS, INCOME_ROWS, INVESTED, KNOWN_BREAKS,
                         LIABILITIES, PAGE, RATIOS, REVENUE, ROLLUPS,
                         UNBALANCED, describe, describe_balance, describe_income)

# Source column position -> short name. The French columns are dropped.
HEADER_STARTS = ["Fiscal Year", "Fiscal Quarter", "Trimestre", "Id", "Total P&C Companies", "Total Soci",
                 "Industry Group", "Groupe", "Return/", "Return Title", "Titre", "Data Point Address/",
                 "Data Point Address Label", "Libell", "FI Inactive Date", "Measure Value"]
KEEP = {0: "fiscal_year", 1: "quarter", 3: "id", 4: "name", 6: "industry_group", 8: "return_code",
        11: "code", 12: "osfi_label", 14: "inactive_date", 15: "value"}

TOTALS = {"1000012": "Total Canadian Property & Casualty", "1000013": "Total Foreign Property & Casualty"}
# When OSFI publishes a newer file the load stops here. Check the new file, then update these four.
CHECKED_MD5 = "803b245c36e18301d469e7ee367e5856"     # the portal's checksum of the file published on 2026-11-23
EXPECTED_ROWS = 2_689_315
EXPECTED_QUARTERS = [f"Q{q} - {y}" for y in (2023, 2024, 2025, 2026) for q in (1, 2, 3, 4) if (y, q) <= (2026, 3)]
CHECK_FIGURES = [("Q2 - 2026", "1000012", "P400801005", Decimal("1511336.85")),
                 ("Q3 - 2026", "1000012", "P400801005", Decimal("1549409.41"))]


class LoadError(Exception):
    pass


def need(ok, message):
    if not ok:
        raise LoadError(message)


def quarter_end(quarter):
    """'Q3 - 2026' -> '2026-09-30'"""
    return quarter[-4:] + {"Q1": "-03-31", "Q2": "-06-30", "Q3": "-09-30", "Q4": "-12-31"}[quarter[:2]]


def _md5(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "md5").hexdigest()


def _build(con, csv_path: Path, expected_rows, check_figures, expected_quarters):
    one = lambda sql, *a: con.execute(sql, list(a)).fetchone()[0]
    con.execute("CREATE TEMP TABLE src AS SELECT * FROM read_csv(?, header=true, all_varchar=true, delim=',', quote='\"')",
                [str(csv_path)])
    cols = [r[0] for r in con.execute("DESCRIBE src").fetchall()]
    need(len(cols) == len(HEADER_STARTS) and all(c.startswith(h) for c, h in zip(cols, HEADER_STARTS)),
         f"The CSV columns are not the ones expected: {cols}")
    picks = ", ".join('"%s" AS %s' % (cols[i].replace('"', '""'), n) for i, n in KEEP.items())
    con.execute(f"CREATE TEMP TABLE pc2 AS SELECT {picks} FROM src")
    con.execute("DROP TABLE src")

    # Whole-file checks
    n = one("SELECT count(*) FROM pc2")
    if expected_rows is not None:
        need(n == expected_rows, f"Expected {expected_rows:,} rows, found {n:,}")
    quarters = [r[0] for r in con.execute("SELECT DISTINCT quarter FROM pc2 ORDER BY right(quarter, 4), quarter").fetchall()]
    need(quarters == list(expected_quarters), f"Expected quarters {list(expected_quarters)}, found {quarters}")
    con.execute("CREATE TEMP TABLE quarters (quarter VARCHAR, quarter_end DATE)")
    con.executemany("INSERT INTO quarters VALUES (?, ?)", [(q, quarter_end(q)) for q in quarters])
    need(one("SELECT count(*) FROM pc2 WHERE return_code IS DISTINCT FROM 'PC2'") == 0, "Found rows that are not PC2")
    bad = one("SELECT count(*) FROM pc2 WHERE try_cast(value AS DECIMAL(24,4)) IS NULL")
    need(bad == 0, f"{bad:,} values are missing or not numbers")
    bad = one("SELECT count(*) FROM pc2 WHERE try_cast(inactive_date AS DATE) IS NULL")
    need(bad == 0, f"{bad:,} inactive dates are missing or not dates")
    dup = one("SELECT count(*) FROM (SELECT 1 FROM pc2 GROUP BY quarter, id, code HAVING count(*) > 1)")
    need(dup == 0, f"{dup:,} quarter/id/code combinations appear more than once")
    for tid, tname in TOTALS.items():
        names = [r[0] for r in con.execute("SELECT DISTINCT name FROM pc2 WHERE id = ?", [tid]).fetchall()]
        need(names == [tname], f"Id {tid} should be '{tname}', found {names}")
    odd = con.execute("SELECT DISTINCT id, name FROM pc2 WHERE (starts_with(name, 'Total ') OR id LIKE '10000%') "
                      "AND id NOT IN ('1000012', '1000013')").fetchall()
    need(not odd, f"Found totals that are not handled: {odd}")
    for q, i, code, want in check_figures:
        got = con.execute("SELECT value::DECIMAL(24,4) FROM pc2 WHERE quarter=? AND id=? AND code=?", [q, i, code]).fetchone()
        need(got is not None and got[0] == want, f"Check figure {code} for {i}, {q}: expected {want}, found {got and got[0]}")

    # Dictionary, from the codes actually present on page 40.08
    # OSFI reworded some labels over time: the column list gained "+25" in older quarters, and the investment grade
    # federal rows were mislabelled from Q4 2024. Any other difference means a code may have changed meaning.
    codes = con.execute("""SELECT code, arg_max(osfi_label, (quarter_end, osfi_label)),
        count(DISTINCT replace(replace(osfi_label, '+25+', '+'), 'Below Investment Grade', 'Investment Grade'))
        FROM pc2 JOIN quarters USING (quarter) WHERE starts_with(code, ?) GROUP BY code ORDER BY code""", [PAGE]).fetchall()
    need(codes, "No page 40.08 rows found")
    con.execute("""CREATE TABLE line_items (code VARCHAR PRIMARY KEY, row_no VARCHAR, col_no VARCHAR, asset_class VARCHAR,
        detail VARCHAR, credit_grade VARCHAR, level VARCHAR, measure VARCHAR, label VARCHAR, osfi_label VARCHAR, label_note VARCHAR)""")
    for code, label, k in codes:
        need(k == 1, f"{code} has {k} different labels")
        try:
            con.execute("INSERT INTO line_items VALUES (?,?,?,?,?,?,?,?,?,?,?)", list(describe(code, label).values()))
        except ValueError as e:
            raise LoadError(str(e)) from e

    # Facts. Companies and OSFI totals never share a table.
    # A few companies changed name. company_name is the latest one, so a company has one name across all quarters.
    con.execute("CREATE TEMP TABLE names AS SELECT id, arg_max(name, quarter_end) AS latest FROM pc2 JOIN quarters USING (quarter) GROUP BY id")
    common = "replace(p.quarter, ' - ', ' ') AS quarter, d.quarter_end"
    items = "l.code, l.asset_class, l.detail, l.credit_grade, l.level, l.measure, l.label, p.value::DECIMAL(24,4) AS value_thousands"
    group = "split_part(p.industry_group, ' ', 1)"
    src = "FROM pc2 p JOIN line_items l USING (code) JOIN quarters d USING (quarter) JOIN names n USING (id)"
    con.execute(f"""CREATE TABLE company_investments AS SELECT {common}, id AS company_id, n.latest AS company_name, p.name AS reported_name,
        {group} AS company_group, p.inactive_date::DATE AS inactive_date, {items} {src}
        WHERE id NOT IN ('1000012', '1000013') ORDER BY ALL""")
    con.execute(f"""CREATE TABLE industry_totals AS SELECT {common}, id AS total_id, p.name AS total_name,
        {group} AS company_group, p.inactive_date::DATE AS inactive_date, {items} {src}
        WHERE id IN ('1000012', '1000013') ORDER BY ALL""")
    kept = one("SELECT (SELECT count(*) FROM company_investments) + (SELECT count(*) FROM industry_totals)")
    need(kept == one("SELECT count(*) FROM pc2 WHERE starts_with(code, ?)", PAGE), "Rows were lost while splitting totals from companies")
    groups = {r[0] for r in con.execute("SELECT DISTINCT company_group FROM company_investments").fetchall()}
    need(groups <= {"Canadian", "Foreign"}, f"Unexpected company groups: {groups}")

    # Do the row roll-ups in the dictionary hold? $2 thousand allows for rounding.
    con.execute("CREATE TEMP VIEW f AS SELECT quarter, id, substr(code,6,3) r, substr(code,9,2) c, value::DECIMAL(24,4) v FROM pc2 WHERE starts_with(code,'P4008')")
    breaks = []
    for parent, kids in ROLLUPS.items():
        marks = ",".join(f"'{k}'" for k in kids)
        breaks += con.execute(f"""SELECT quarter, id, '{parent}' AS row_no, sum(v) FILTER (r='{parent}') AS reported,
            sum(v) FILTER (r IN ({marks})) AS parts FROM f WHERE c='35' GROUP BY quarter, id
            HAVING abs(coalesce(reported,0) - coalesce(parts,0)) > 2""").fetchall()
    cross = con.execute("""SELECT quarter, id, r, sum(v) FILTER (c='35') t, sum(v) FILTER (c IN ('05','10','15','20','25','30')) p
        FROM f GROUP BY quarter, id, r HAVING abs(coalesce(t,0)-coalesce(p,0)) > 2 AND r < '500' OR
        (r='899' AND abs(coalesce(t,0)-coalesce(p,0)) > 2)""").fetchall()
    cross = [r for r in cross if r[:3] not in KNOWN_BREAKS]
    need(not breaks, f"{len(breaks)} subtotals do not equal their parts, first: {breaks[:3]}")
    need(not cross, f"{len(cross)} rows where the columns do not add to the balance sheet value, first: {cross[:3]}")

    lines = _build_balance_sheet(con, one)
    income = _build_income_statement(con, one)
    ratios = _build_ratios(con, one)

    con.execute("CREATE TABLE load_info AS SELECT ? AS source_file, ? AS source_bytes, ? AS source_md5, ? AS source_rows, ? AS kept_rows, now()::TIMESTAMP AS loaded_at",
                [csv_path.name, csv_path.stat().st_size, _md5(csv_path), n, kept])
    return n, kept, lines, income, ratios


def _build_balance_sheet(con, one):
    """Pages 92.10 and 92.11, Canadian insurers only. Returns the number of rows kept.

    One foreign company files these pages, and its figures and OSFI's foreign total don't balance, so foreign rows are left out.
    """
    con.execute("""CREATE TEMP TABLE bs AS SELECT * FROM pc2 WHERE left(code, 5) IN (?, ?) AND right(code, 2) = ?
        AND starts_with(industry_group, 'Canadian')""", [ASSETS, LIABILITIES, CURRENT])
    codes = con.execute("""SELECT code, arg_max(osfi_label, (quarter_end, osfi_label)), count(DISTINCT osfi_label)
        FROM bs JOIN quarters USING (quarter) GROUP BY code ORDER BY code""").fetchall()
    need(codes, "No balance sheet rows found")
    con.execute("CREATE TABLE balance_sheet_lines (code VARCHAR PRIMARY KEY, section VARCHAR, line VARCHAR, level VARCHAR, osfi_label VARCHAR)")
    for code, label, k in codes:
        need(k == 1, f"{code} has {k} different labels")
        try:
            con.execute("INSERT INTO balance_sheet_lines VALUES (?,?,?,?,?)", list(describe_balance(code, label).values()))
        except ValueError as e:
            raise LoadError(str(e)) from e
    common = """replace(p.quarter, ' - ', ' ') AS quarter, d.quarter_end, {}, split_part(p.industry_group, ' ', 1) AS company_group,
        l.code, l.section, l.line, l.level, p.value::DECIMAL(24,4) AS value_thousands
        FROM bs p JOIN balance_sheet_lines l USING (code) JOIN quarters d USING (quarter) JOIN names n USING (id)"""
    con.execute("CREATE TABLE company_balance_sheet AS SELECT " + common.format(
        "id AS company_id, n.latest AS company_name, p.name AS reported_name") + " WHERE id NOT IN ('1000012', '1000013') ORDER BY ALL")
    con.execute("CREATE TABLE industry_balance_sheet AS SELECT " + common.format(
        "id AS total_id, p.name AS total_name") + " WHERE id = '1000012' ORDER BY ALL")
    kept = one("SELECT (SELECT count(*) FROM company_balance_sheet) + (SELECT count(*) FROM industry_balance_sheet)")
    need(kept == one("SELECT count(*) FROM bs"), "Balance sheet rows were lost while splitting totals from companies")

    # Do the lines add up, does each balance sheet balance, and is OSFI's total the sum of the companies?
    con.execute("CREATE TEMP VIEW b AS SELECT quarter, id, left(code, length(code) - 2) r, value::DECIMAL(24,4) v FROM bs")
    off = []
    for parent, kids in [*BALANCE_ROLLUPS.items(), ("P9211799", ["P921089"])]:
        marks = ",".join(f"'{k}'" for k in kids)
        found = con.execute(f"""SELECT quarter, id, '{parent}', sum(v) FILTER (r = '{parent}') AS reported, sum(v) FILTER (r IN ({marks})) AS parts
            FROM b GROUP BY quarter, id HAVING abs(coalesce(reported, 0) - coalesce(parts, 0)) > 2""").fetchall()
        off += [f for f in found if kids != ["P921089"] or f[:2] not in UNBALANCED]
    need(not off, f"{len(off)} balance sheet totals do not equal their parts, first: {off[:3]}")
    off = con.execute("""SELECT quarter, r FROM b GROUP BY quarter, r
        HAVING abs(coalesce(sum(v) FILTER (id <> '1000012'), 0) - coalesce(sum(v) FILTER (id = '1000012'), 0)) > 1""").fetchall()
    need(not off, f"OSFI's Canadian balance sheet total is not the sum of the companies, first: {off[:3]}")
    return kept


def _build_income_statement(con, one):
    """Page 92.22 and two totals from page 92.42, Canadian insurers only. Returns the number of rows kept.

    OSFI's figures are for the year to date. quarter_only is this quarter's figure less the one before it in the same year. A line left blank
    in a quarter the company did file counts as nil, which is how OSFI's own totals treat it. With no filing to subtract, it is NULL.
    """
    extra = [f"{r}{CURRENT}" for r in INCOME_ROWS if not r.startswith(INCOME)]
    con.execute(f"""CREATE TEMP TABLE inc AS SELECT * FROM pc2 WHERE ((starts_with(code, '{INCOME}') AND right(code, 2) = '{CURRENT}')
        OR code IN ({",".join(f"'{c}'" for c in extra)})) AND starts_with(industry_group, 'Canadian')""")
    codes = con.execute("""SELECT code, arg_max(osfi_label, (quarter_end, osfi_label)) FROM inc JOIN quarters USING (quarter)
        GROUP BY code ORDER BY code""").fetchall()
    need(codes, "No income statement rows found")
    con.execute("CREATE TABLE income_statement_lines (code VARCHAR PRIMARY KEY, section VARCHAR, line VARCHAR, level VARCHAR, effect VARCHAR, osfi_label VARCHAR)")
    for code, label in codes:
        try:
            con.execute("INSERT INTO income_statement_lines VALUES (?,?,?,?,?,?)", list(describe_income(code, label).values()))
        except ValueError as e:
            raise LoadError(str(e)) from e
    con.execute("""CREATE TEMP TABLE flows AS SELECT i.*, d.quarter_end, i.value::DECIMAL(24,4) AS ytd,
        CASE WHEN month(d.quarter_end) = 3 THEN ytd WHEN f.id IS NOT NULL THEN ytd - coalesce(b.value::DECIMAL(24,4), 0) END AS alone
        FROM inc i JOIN quarters d USING (quarter)
        LEFT JOIN quarters pd ON pd.quarter_end = last_day(d.quarter_end - INTERVAL 3 MONTH) AND month(d.quarter_end) <> 3
        LEFT JOIN (SELECT DISTINCT quarter, id FROM inc) f ON f.quarter = pd.quarter AND f.id = i.id
        LEFT JOIN inc b ON b.quarter = pd.quarter AND b.id = i.id AND b.code = i.code""")
    common = """replace(p.quarter, ' - ', ' ') AS quarter, p.quarter_end, {}, split_part(p.industry_group, ' ', 1) AS company_group,
        l.code, l.section, l.line, l.level, p.ytd AS year_to_date_thousands, p.alone AS quarter_only_thousands
        FROM flows p JOIN income_statement_lines l USING (code) JOIN names n USING (id)"""
    con.execute("CREATE TABLE company_income_statement AS SELECT " + common.format(
        "id AS company_id, n.latest AS company_name, p.name AS reported_name") + " WHERE id NOT IN ('1000012', '1000013') ORDER BY ALL")
    con.execute("CREATE TABLE industry_income_statement AS SELECT " + common.format(
        "id AS total_id, p.name AS total_name") + " WHERE id = '1000012' ORDER BY ALL")
    kept = one("SELECT (SELECT count(*) FROM company_income_statement) + (SELECT count(*) FROM industry_income_statement)")
    need(kept == one("SELECT count(*) FROM inc"), "Income statement rows were lost or repeated")

    con.execute("CREATE TEMP VIEW i AS SELECT quarter, id, left(code, length(code) - 2) r, ytd v FROM flows")
    off = []
    for parent, kids in INCOME_ROLLUPS.items():
        parts = " + ".join(f"{INCOME_ROWS[k][3]} * coalesce(sum(v) FILTER (r = '{k}'), 0)" for k in kids)
        off += con.execute(f"""SELECT quarter, id, '{parent}', sum(v) FILTER (r = '{parent}') AS reported, {parts} AS parts
            FROM i GROUP BY quarter, id HAVING abs(coalesce(reported, 0) - parts) > 2""").fetchall()
    need(not off, f"{len(off)} income statement totals do not equal their parts, first: {off[:3]}")
    off = con.execute("""SELECT quarter, r FROM i GROUP BY quarter, r
        HAVING abs(coalesce(sum(v) FILTER (id <> '1000012'), 0) - coalesce(sum(v) FILTER (id = '1000012'), 0)) > 1""").fetchall()
    need(not off, f"OSFI's Canadian income statement total is not the sum of the companies, first: {off[:3]}")
    return kept


# Ratios to read with care: (ids, period or None for any, quarter ends, ratios divided by, reason)
_TD_ERRORS = "Affected by the filing errors in Q1 2024, so don't rely on it."
_INCOME_ERRORS, _BALANCE_ERRORS = ("1000012", "27935", "27833"), ("1000012", "27935", "27839", "27968")
_YEAR_AFTER = ("2024-03-31", "2024-06-30", "2024-09-30", "2024-12-31", "2025-03-31")   # their averages include the Q1 2024 balance sheet
CAUTIONS = [
    (_INCOME_ERRORS, "quarter", ("2024-03-31", "2024-06-30"), ("revenue",), _TD_ERRORS),
    (_INCOME_ERRORS, "year to date", ("2024-03-31",), ("revenue",), _TD_ERRORS),
    # The four quarters to Q1 2025 start with Q2 2024 alone, which is misstated the other way
    (_INCOME_ERRORS, "last four quarters", ("2024-03-31", "2025-03-31"), ("revenue", "invested", "equity"), _TD_ERRORS),
    (_BALANCE_ERRORS, "last four quarters", _YEAR_AFTER, ("invested", "equity"), _TD_ERRORS),
]
AFFILIATE_LIMIT = 25    # percent. In 2025 insurers are either at 22% or less, or at 49% or more.
SMALL_REVENUE = 1000    # C$ thousands


def _build_ratios(con, one):
    """The ratios in dictionary.RATIOS, for each insurer and OSFI's Canadian total. Returns the number of ratios.

    A line left blank counts as nil if the insurer filed that quarter. Ratios on revenue cover the quarter, the year to date and the last four
    quarters. Yield and return on equity cover the last four quarters only, divided by the average of the five quarter-end balances.
    """
    con.execute("CREATE TABLE ratio_definitions (position INTEGER, ratio VARCHAR PRIMARY KEY, formula VARCHAR, source VARCHAR, divided_by VARCHAR)")
    con.executemany("INSERT INTO ratio_definitions VALUES (?,?,?,?,?)",
                    [(i, name, words, source, by) for i, (name, (_, by, words, source)) in enumerate(RATIOS.items(), 1)])
    con.execute("CREATE TEMP TABLE parts (item VARCHAR, r VARCHAR, sign INTEGER)")
    con.executemany("INSERT INTO parts VALUES (?,?,?)", [(name, r, s) for name, (rows, *_) in RATIOS.items() for r, s in rows.items()] + [("revenue", REVENUE, 1)])
    # Year-to-date amount of each item for each filing
    con.execute("""CREATE TEMP TABLE amounts AS SELECT f.id, f.quarter_end AS d, p.item, sum(p.sign * coalesce(x.ytd, 0)) AS ytd
        FROM (SELECT DISTINCT id, quarter_end FROM flows) f CROSS JOIN parts p
        LEFT JOIN flows x ON x.id = f.id AND x.quarter_end = f.quarter_end AND x.code = p.r || '01' GROUP BY ALL""")
    con.execute("""CREATE TEMP TABLE spans AS WITH a AS (SELECT n.*, b.ytd AS before, y.ytd AS last_year, z.ytd AS same_last_year,
            (SELECT count(*) FROM amounts k WHERE k.id = n.id AND k.item = n.item AND k.d <= n.d AND k.d > last_day(n.d - INTERVAL 12 MONTH)) AS filed
            FROM amounts n LEFT JOIN amounts b ON b.id = n.id AND b.item = n.item AND b.d = last_day(n.d - INTERVAL 3 MONTH)
            LEFT JOIN amounts y ON y.id = n.id AND y.item = n.item AND y.d = make_date(year(n.d) - 1, 12, 31)
            LEFT JOIN amounts z ON z.id = n.id AND z.item = n.item AND z.d = last_day(n.d - INTERVAL 12 MONTH))
        SELECT id, d, item, 'year to date' AS period, ytd AS amount FROM a
        UNION ALL SELECT id, d, item, 'quarter', CASE WHEN month(d) = 3 THEN ytd ELSE ytd - before END FROM a
        UNION ALL SELECT id, d, item, 'last four quarters', CASE WHEN filed < 4 THEN NULL WHEN month(d) = 12 THEN ytd
            ELSE ytd + last_year - same_last_year END FROM a""")
    listed = lambda rows: ",".join(f"'{r}{CURRENT}'" for r in rows)
    con.execute(f"""CREATE TEMP TABLE averages AS WITH b AS (SELECT id, d.quarter_end AS d,
            coalesce(sum(value::DECIMAL(24,4)) FILTER (code IN ({listed(INVESTED)})), 0) AS invested,
            coalesce(sum(value::DECIMAL(24,4)) FILTER (code = '{AFFILIATES}{CURRENT}'), 0) AS affiliates,
            coalesce(sum(value::DECIMAL(24,4)) FILTER (code = '{EQUITY}{CURRENT}'), 0) AS equity
            FROM bs JOIN quarters d USING (quarter) GROUP BY ALL)
        SELECT n.id, n.d, avg(b.invested) AS invested, avg(b.affiliates) AS affiliates, avg(b.equity) AS equity
        FROM b n JOIN b ON b.id = n.id AND b.d <= n.d AND b.d >= last_day(n.d - INTERVAL 12 MONTH) GROUP BY ALL HAVING count(*) = 5""")
    flawed = " ".join(f"WHEN id IN ({','.join(repr(i) for i in ids)}) AND period = '{period}' AND d IN ({','.join(f'DATE {q!r}' for q in ends)}) "
                      f"AND by_what IN ({','.join(repr(b) for b in by)}) THEN '{why.replace(chr(39), chr(39) * 2)}'" for ids, period, ends, by, why in CAUTIONS)
    con.execute(f"""CREATE TEMP TABLE worked AS WITH j AS (SELECT s.id, s.d, s.period, r.position, r.ratio, r.divided_by AS by_what, s.amount AS top,
            CASE r.divided_by WHEN 'revenue' THEN v.amount WHEN 'invested' THEN a.invested ELSE a.equity END AS bottom,
            100 * a.affiliates / nullif(a.affiliates + a.invested, 0) AS affiliate_share
            FROM spans s JOIN ratio_definitions r ON r.ratio = s.item
            JOIN spans v ON v.item = 'revenue' AND v.id = s.id AND v.d = s.d AND v.period = s.period
            LEFT JOIN averages a ON a.id = s.id AND a.d = s.d
            WHERE r.divided_by = 'revenue' OR s.period = 'last four quarters')
        SELECT *, CASE {flawed}
            WHEN by_what = 'invested' AND id <> '1000012' AND affiliate_share > {AFFILIATE_LIMIT} THEN 'Misleading: ' || round(affiliate_share)::INTEGER ||
                '% of this insurer''s cash and investments is stakes in affiliates, which this yield leaves out.'
            WHEN by_what = 'revenue' AND bottom < {SMALL_REVENUE} THEN 'Revenue is under C$1 million, so this ratio means little.'
            WHEN by_what = 'revenue' AND abs(top) > 2 * bottom THEN 'Far outside the normal range, usually because the insurer writes little business.' END AS caution
        FROM j WHERE top IS NOT NULL AND bottom > 0""")
    common = """replace(d.quarter, ' - ', ' ') AS quarter, d.quarter_end, {}, w.period, w.ratio, round(100 * w.top::DOUBLE / w.bottom::DOUBLE, 4) AS percent,
        w.top::DECIMAL(24,4) AS numerator_thousands, w.bottom::DECIMAL(24,4) AS denominator_thousands, w.caution
        FROM worked w JOIN quarters d ON d.quarter_end = w.d"""
    con.execute("CREATE TABLE company_ratios AS SELECT " + common.format("w.id AS company_id, n.latest AS company_name, p.name AS reported_name") +
                " JOIN names n ON n.id = w.id JOIN (SELECT quarter, id, max(name) AS name FROM flows GROUP BY ALL) p ON p.id = w.id AND p.quarter = d.quarter"
                " WHERE w.id <> '1000012' ORDER BY d.quarter_end, n.latest, w.id, w.period, w.position")
    con.execute("CREATE TABLE industry_ratios AS SELECT " + common.format("w.id AS total_id") +
                " WHERE w.id = '1000012' ORDER BY d.quarter_end, w.period, w.position")
    kept = one("SELECT (SELECT count(*) FROM company_ratios) + (SELECT count(*) FROM industry_ratios)")
    need(kept == one("SELECT count(*) FROM worked"), "Ratios were lost or repeated")
    # IBC's net ratio must leave exactly OSFI's insurance service result
    off = con.execute(f"""SELECT f.quarter, f.id FROM (SELECT quarter, quarter_end, id, sum(ytd) FILTER (code = '{REVENUE}01') AS revenue,
        sum(ytd) FILTER (code = 'P922219901') AS result FROM flows GROUP BY ALL) f JOIN amounts a ON a.id = f.id AND a.d = f.quarter_end
        AND a.item = 'Net insurance service ratio' WHERE abs(coalesce(revenue, 0) - a.ytd - coalesce(result, 0)) > 2""").fetchall()
    need(not off, f"The net insurance service ratio doesn't agree with OSFI's insurance service result, first: {off[:3]}")
    return kept


def load(csv_path, db_path=DB_PATH, force=False, expected_rows=EXPECTED_ROWS, check_figures=CHECK_FIGURES,
         expected_quarters=EXPECTED_QUARTERS):
    """Build the database. Returns a short status line; raises LoadError if any check fails."""
    csv_path, db_path = Path(csv_path), Path(db_path)
    need(csv_path.is_file(), f"File not found: {csv_path}")
    if db_path.exists() and not force:
        with duckdb.connect(str(db_path), read_only=True) as con:
            name, size = con.execute("SELECT source_file, source_bytes FROM load_info").fetchone()
        if (name, size) == (csv_path.name, csv_path.stat().st_size):
            return f"Already loaded from {name}. Use --force to rebuild."
        raise LoadError(f"The database was built from a different file ({name}). Use --force to replace it.")
    db_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = db_path.with_name(db_path.name + ".building")
    leftovers = [tmp, tmp.with_name(tmp.name + ".wal")]
    for p in leftovers:
        p.unlink(missing_ok=True)
    try:
        con = duckdb.connect(str(tmp))
        try:
            n, kept, lines, income, ratios = _build(con, csv_path, expected_rows, check_figures, expected_quarters)
        finally:
            con.close()
        tmp.replace(db_path)
    except duckdb.Error as e:
        raise LoadError(f"DuckDB could not load the file: {e}") from e
    finally:
        for p in leftovers:
            p.unlink(missing_ok=True)
    return f"Loaded {n:,} rows, kept {kept:,} investment, {lines:,} balance sheet and {income:,} income statement rows, and worked out {ratios:,} ratios. All checks passed."


def main():
    ap = argparse.ArgumentParser(description="Load the OSFI PC2 CSV into DuckDB")
    ap.add_argument("csv")
    ap.add_argument("--force", action="store_true", help="rebuild even if already loaded")
    a = ap.parse_args()
    t = time.time()
    try:
        print(load(a.csv, force=a.force), f"({time.time() - t:.1f}s)")
    except LoadError as e:
        sys.exit(f"LOAD STOPPED: {e}")


if __name__ == "__main__":
    main()
