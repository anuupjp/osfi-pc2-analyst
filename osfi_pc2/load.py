"""Load the OSFI PC2 CSV once into a small DuckDB file.

    python -m osfi_pc2.load "path/to/property_and_casualty_companies_quarterly_pc2.csv"

The source file is only read. The database is built under a temporary name and takes its
final name only after every check passes, so a failed load never leaves a half-built file.
"""
import argparse
import sys
import time
from decimal import Decimal
from pathlib import Path

import duckdb

from .config import DB_PATH
from .dictionary import (ASSETS, BALANCE_ROLLUPS, CURRENT, INCOME, INCOME_ROLLUPS, INCOME_ROWS, KNOWN_BREAKS, LIABILITIES, PAGE, ROLLUPS,
                         UNBALANCED, describe, describe_balance, describe_income)

# Source column position -> short name. The French columns are dropped.
HEADER_STARTS = ["Fiscal Year", "Fiscal Quarter", "Trimestre", "Id", "Total P&C Companies", "Total Soci",
                 "Industry Group", "Groupe", "Return/", "Return Title", "Titre", "Data Point Address/",
                 "Data Point Address Label", "Libell", "FI Inactive Date", "Measure Value"]
KEEP = {0: "fiscal_year", 1: "quarter", 3: "id", 4: "name", 6: "industry_group", 8: "return_code",
        11: "code", 12: "osfi_label", 14: "inactive_date", 15: "value"}

TOTALS = {"1000012": "Total Canadian Property & Casualty", "1000013": "Total Foreign Property & Casualty"}
# When OSFI publishes a newer file the load stops here. Check the new file, then update these two.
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

    con.execute("CREATE TABLE load_info AS SELECT ? AS source_file, ? AS source_bytes, ? AS source_rows, ? AS kept_rows, now()::TIMESTAMP AS loaded_at",
                [csv_path.name, csv_path.stat().st_size, n, kept])
    return n, kept, lines, income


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
            n, kept, lines, income = _build(con, csv_path, expected_rows, check_figures, expected_quarters)
        finally:
            con.close()
        tmp.replace(db_path)
    except duckdb.Error as e:
        raise LoadError(f"DuckDB could not load the file: {e}") from e
    finally:
        for p in leftovers:
            p.unlink(missing_ok=True)
    return f"Loaded {n:,} rows, kept {kept:,} investment, {lines:,} balance sheet and {income:,} income statement rows. All checks passed."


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
