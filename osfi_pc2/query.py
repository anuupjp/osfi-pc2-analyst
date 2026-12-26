"""Run one read-only SELECT, with a table allowlist, a time limit and a row cap."""
import json
import re
import threading
from dataclasses import dataclass, field
from datetime import date

import duckdb

from .config import QUERY_TIMEOUT_S, ROW_CAP, data_path

TABLES = {"company_investments", "industry_totals", "line_items",
          "company_balance_sheet", "industry_balance_sheet", "balance_sheet_lines",
          "company_income_statement", "industry_income_statement", "income_statement_lines",
          "company_ratios", "industry_ratios", "ratio_definitions"}
BALANCE = {"company_balance_sheet", "industry_balance_sheet"}
INCOME = {"company_income_statement", "industry_income_statement"}
RATIOS = {"company_ratios", "industry_ratios"}
TABLE_FUNCTIONS = {"unnest", "range", "generate_series"}

SUM_WARNING = ("This query adds up company figures. On page 40.08 the Canadian companies add up to more than OSFI's "
               "own Canadian total in every quarter, probably because parents and subsidiaries both report the same assets. "
               "Use industry_totals for industry figures.")

STATEMENT_SUM_WARNING = ("This query adds up company statements. Use industry_balance_sheet or industry_income_statement for industry figures. "
                         "OSFI's total there is the sum of the companies, so a subsidiary can be counted both on its own and inside its parent.")
Q1_2024_WARNING = ("Q1 2024 balance sheets have filing errors. TD Direct Insurance Inc. repeats Security National Insurance Company's figures, which "
                   "overstates OSFI's Canadian total by nearly all of TD Direct's reported amount, which is about C$6.0 billion for total assets. Primmum Insurance Company's assets don't equal its "
                   "liabilities and equity.")

INCOME_2024_WARNING = ("The Q1 2024 income statements have filing errors, which overstate OSFI's Canadian total. TD Direct Insurance Inc. repeats Security "
                       "National Insurance Company's figures, and TD General Insurance Company repeats its revenue and insurance expenses. "
                       "So industry revenue for Q1 2024 is too high, and a fall from it to a later quarter is overstated or not real. "
                       "Q2 2024 on its own is misstated the other way, because Q1 is subtracted. Year-to-date figures from Q2 2024 on are not affected.")
YTD_WARNING = ("Year-to-date figures already include the earlier quarters of that year, so never add them across quarters. "
               "Add quarter_only_thousands instead, or use the Q4 year-to-date figure for a full year.")

CAUTION_WARNING = ("This query left out the caution column, which marks ratios that mislead. Select it, or filter on caution IS NULL and say so, before you answer.")
RATIO_SUM_WARNING = "Ratios can't be added up or averaged across companies or quarters. Divide the sum of the numerators by the sum of the denominators, or use industry_ratios."

# Breaks in the industry's figures. Each matters when a result compares a quarter before it with one on or after it.
NEW_FILERS_BREAK = ("This comparison crosses Q1 2024, when six TD and RBC insurers start reporting, so part of any rise comes from more companies "
                    "reporting. Say so in the answer.")
Q4_2025_BREAK = ("This comparison crosses Q4 2025, when OSFI's Canadian total on page 40.08 falls, mostly in bonds, while the companies' own figures rise. "
                 "OSFI's file does not explain it. Say so in the answer.")



def for_reader(result, queries):
    """A result's warning in words for the person reading, and whether it is only a small note. The originals speak to Claude."""
    text = (result.warning or "").replace(" Say so in the answer.", "")
    if CAUTION_WARNING not in text:
        return text, False
    others = text.replace(CAUTION_WARNING, "").strip()
    if any("caution" in q.columns for q in queries):
        note = "This query used ratios without their caution marks. Another query here shows the marks in its caution column."
        return " ".join(filter(None, [others, note])), not others
    note = "This query used ratios without checking which ones the app marks as misleading, so read them with care. The All quarters table shows any marks."
    return " ".join(filter(None, [others, note])), False


class QueryError(Exception):
    """The query was refused or failed. The message is safe to show to the model."""


@dataclass
class Result:
    sql: str
    columns: list = field(default_factory=list)
    rows: list = field(default_factory=list)
    truncated: bool = False
    warning: str | None = None
    error: str | None = None


def connect(db_path=None):
    con = duckdb.connect(str(db_path or data_path()), read_only=True, config={"enable_external_access": "false"})
    # Connections open at the same time share one database, so another visitor's may have locked the settings already
    try:
        con.execute("SET lock_configuration = true")
    except duckdb.InvalidInputException:
        if not _locked(con):
            con.close()
            raise
    return con


def _locked(con):
    locked, outside = con.execute("SELECT current_setting('lock_configuration'), current_setting('enable_external_access')").fetchone()
    return locked and not outside


def _walk(node):
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from _walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from _walk(v)


def check(con, sql):
    """Refuse anything that isn't a single SELECT over the allowed tables. Returns the parsed nodes."""
    try:
        tree = json.loads(con.execute("SELECT json_serialize_sql(?)", [sql]).fetchone()[0])
    except duckdb.Error as e:
        raise QueryError(f"Could not read the SQL: {e}") from e
    if tree.get("error"):
        raise QueryError(f"Only a single valid SELECT is allowed. {tree.get('error_message', '')}".strip())
    if len(tree["statements"]) != 1:
        raise QueryError("Send one SELECT at a time.")
    nodes = list(_walk(tree))
    ctes = {e["key"].lower() for n in nodes for e in ((n.get("cte_map") or {}).get("map") or []) if "key" in e}
    for n in nodes:
        kind = n.get("type")
        if kind == "BASE_TABLE":
            name = n["table_name"].lower()
            schema = (n.get("schema_name") or "").lower()
            if schema not in ("", "main") or n.get("catalog_name") or name not in TABLES | ctes:
                raise QueryError(f"Table not allowed: {name}. Use {', '.join(sorted(TABLES))}.")
        elif kind == "TABLE_FUNCTION":
            name = n["function"]["function_name"].lower()
            if name not in TABLE_FUNCTIONS:
                raise QueryError(f"Table function not allowed: {name}")
    return nodes


def _tables(nodes):
    return {n["table_name"].lower() for n in nodes if n.get("type") == "BASE_TABLE"}


def _warning(nodes, rows):
    """Known problems with the data that this query touches."""
    tables, out = _tables(nodes), []
    if _sums_companies(nodes):
        out.append(SUM_WARNING if "company_investments" in tables else STATEMENT_SUM_WARNING)
    seen = {str(n["literal"].get("text")).lower() for n in nodes if isinstance(n.get("literal"), dict)}
    seen |= {str(v).lower() for row in rows for v in row if isinstance(v, (str, date))}
    if tables & BALANCE and seen & {"q1 2024", "2024-03-31"}:
        out.append(Q1_2024_WARNING)
    if tables & INCOME:
        if seen & {"q1 2024", "2024-03-31", "q2 2024", "2024-06-30"}:
            out.append(INCOME_2024_WARNING)
        cols = {n["column_names"][-1].lower() for n in nodes if n.get("column_names")}
        funcs = {str(n.get("function_name", "")).lower() for n in nodes}
        if "year_to_date_thousands" in cols and funcs & {"sum", "avg"} and sum(bool(re.fullmatch(r"q[1-4] 20\d\d", s)) for s in seen) != 1:
            out.append(YTD_WARNING)
    if tables & RATIOS:
        cols = {n["column_names"][-1].lower() for n in nodes if n.get("column_names")}
        if "percent" in cols and "caution" not in cols:
            out.append(CAUTION_WARNING)
        if "percent" in cols and {str(n.get("function_name", "")).lower() for n in nodes} & {"sum", "avg"}:
            out.append(RATIO_SUM_WARNING)
    if tables & {"industry_totals", "industry_balance_sheet", "industry_income_statement", "industry_ratios"} and not ("1000013" in seen and "1000012" not in seen):
        ends = {_quarter_end(s) for s in seen} - {None}
        if ends and min(ends) < "2024-03-31" <= max(ends):
            out.append(NEW_FILERS_BREAK)
        if "industry_totals" in tables and ends and min(ends) < "2025-12-31" <= max(ends):
            out.append(Q4_2025_BREAK)
    return " ".join(out) or None


def _quarter_end(text):
    """'q3 2026' or '2026-09-30' -> '2026-09-30'. None for anything else."""
    if m := re.fullmatch(r"q([1-4]) (20\d\d)", text):
        return m[2] + {"1": "-03-31", "2": "-06-30", "3": "-09-30", "4": "-12-31"}[m[1]]
    return text if re.fullmatch(r"20\d\d-(03-31|06-30|09-30|12-31)", text) else None


def _sums_companies(nodes):
    tables = _tables(nodes)
    funcs = {str(n.get("function_name", "")).lower() for n in nodes}
    cols = {n["column_names"][-1].lower() for n in nodes if n.get("column_names")}
    consts = {str(n["literal"].get("text")).lower() for n in nodes if isinstance(n.get("literal"), dict)}
    if not tables & {"company_investments", "company_balance_sheet", "company_income_statement"} or not funcs & {"sum", "avg"}:
        return False
    return not cols & {"company_name", "company_id"} and not ("foreign" in consts and "canadian" not in consts)


def run(con, sql, cap=ROW_CAP, timeout=QUERY_TIMEOUT_S) -> Result:
    sql = re.sub(r";\s*$", "", sql.strip())
    nodes = check(con, sql)
    cur = con.cursor()
    timer = threading.Timer(timeout, cur.interrupt)
    timer.start()
    try:
        cur.execute(sql)
        columns = [d[0] for d in cur.description]
        rows = cur.fetchmany(cap + 1)
    except duckdb.InterruptException as e:
        raise QueryError(f"The query ran longer than {timeout} seconds and was stopped.") from e
    except duckdb.Error as e:
        raise QueryError(str(e)) from e
    finally:
        timer.cancel()
        cur.close()
    return Result(sql, columns, rows[:cap], len(rows) > cap, _warning(nodes, rows[:cap]))
