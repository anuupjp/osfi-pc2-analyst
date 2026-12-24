"""Run one read-only SELECT, with a table allowlist, a time limit and a row cap."""
import json
import re
import threading
from dataclasses import dataclass, field

import duckdb

from .config import DB_PATH, QUERY_TIMEOUT_S, ROW_CAP

TABLES = {"company_investments", "industry_totals", "line_items"}
TABLE_FUNCTIONS = {"unnest", "range", "generate_series"}

SUM_WARNING = ("This query adds up company figures. On page 40.08 the Canadian companies add up to more than OSFI's "
               "own Canadian total in every quarter, probably because parents and subsidiaries both report the same assets. "
               "Use industry_totals for industry figures.")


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


def connect(db_path=DB_PATH):
    con = duckdb.connect(str(db_path), read_only=True, config={"enable_external_access": "false"})
    con.execute("SET lock_configuration = true")
    return con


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


def _sums_companies(nodes):
    tables = {n["table_name"].lower() for n in nodes if n.get("type") == "BASE_TABLE"}
    funcs = {str(n.get("function_name", "")).lower() for n in nodes}
    cols = {n["column_names"][-1].lower() for n in nodes if n.get("column_names")}
    consts = {str(n["literal"].get("text")).lower() for n in nodes if isinstance(n.get("literal"), dict)}
    if "company_investments" not in tables or not funcs & {"sum", "avg"}:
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
    return Result(sql, columns, rows[:cap], len(rows) > cap, SUM_WARNING if _sums_companies(nodes) else None)
