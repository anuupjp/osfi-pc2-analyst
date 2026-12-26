"""Ask the original app the same verified questions, to see what this project adds.

The original is ai_data_analyst.py from awesome-llm-apps by Shubham Saboo (Apache-2.0),
https://github.com/Shubhamsaboo/awesome-llm-apps/tree/main/starter_ai_agents/ai_data_analysis_agent, at commit 4e7cb56.
`preprocess_and_save` and `build_agent` below are copied from it. What differs from the original:

- Claude Haiku 5.5 replaces gpt-4o, so both apps use the same model.
- It is called from this script instead of its Streamlit page. Like the page, it reloads the file and starts fresh for each question.
- It gets only the page 40.08 rows, with OSFI's own columns and labels unchanged. The full file is about 1.2 GB,
  well over the 200 MB the original's upload box accepts, and this is the same data this project uses.
- Agno's usage reporting is off, and the script stops at a spending limit. Neither changes an answer.

It needs its own environment, because the original uses other package versions:

    python -m venv .venv-original
    .venv-original/Scripts/python -m pip install -r evals/requirements-original.txt
    .venv-original/Scripts/python evals/compare_with_original.py --prepare "path/to/property_and_casualty_companies_quarterly_pc2.csv"
    .venv-original/Scripts/python evals/compare_with_original.py

--prepare is needed once and makes no API calls. The last command is billed to your Anthropic account.
"""
import argparse
import csv
import getpass
import json
import logging
import os
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

os.environ["AGNO_TELEMETRY"] = "false"
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]

import anthropic  # noqa: E402
import duckdb  # noqa: E402
import httpx2  # noqa: E402
import pandas as pd  # noqa: E402
from agno.agent import Agent  # noqa: E402
from agno.models.anthropic import Claude  # noqa: E402
from agno.tools.duckdb import DuckDbTools  # noqa: E402
from agno.tools.pandas import PandasTools  # noqa: E402
from grade import grade  # noqa: E402

from osfi_pc2.config import DB_PATH, DEFAULT_MODEL, PRICES, ROOT  # noqa: E402

INPUT = ROOT / "data" / "page_4008_for_original.csv"
WORKERS = 4
MAX_CALLS = 40      # calls to Claude for one question, in case the original gets stuck in a loop
LONG_PROMPT = 100_000   # Haiku 5.5 costs five times as much for prompts over this many tokens


# ---- copied from the original ----------------------------------------------------------------------------------------
def preprocess_and_save(path):
    df = pd.read_csv(path, encoding='utf-8', na_values=['NA', 'N/A', 'missing'])
    # Parse dates and numeric columns
    for col in df.columns:
        if 'date' in col.lower():
            df[col] = pd.to_datetime(df[col], errors='coerce')
        elif df[col].dtype == 'object':
            try:
                df[col] = pd.to_numeric(df[col])
            except (ValueError, TypeError):
                # Keep as is if conversion fails
                pass
    with tempfile.NamedTemporaryFile(delete=False, suffix=".csv", dir=".") as temp_file:
        temp_path = temp_file.name
        # Save the DataFrame to the temporary CSV file with quotes around string fields
        df.to_csv(temp_path, index=False, quoting=csv.QUOTE_ALL)
    return temp_path


def build_agent(temp_path, client):
    duckdb_tools = DuckDbTools()
    duckdb_tools.load_local_csv_to_table(
        path=temp_path,
        table="uploaded_data",
    )
    return duckdb_tools, Agent(
        model=Claude(id=DEFAULT_MODEL, client=client),
        tools=[duckdb_tools, PandasTools()],
        system_message="You are an expert data analyst. Use the 'uploaded_data' table to answer user queries. Generate SQL queries using DuckDB tools to solve the user's query. Provide clear and concise answers with the results.",
        markdown=True,
    )
# ---- end of the copied part ------------------------------------------------------------------------------------------


class Meter:
    """Counts tokens and cost for one question from Claude's own responses, and stops at the limits."""
    spent, lock = 0.0, threading.Lock()

    def __init__(self, max_usd):
        self.max_usd, self.calls, self.cost, self.stopped = max_usd, 0, 0.0, None
        self.tokens = dict(input=0, output=0, cache_read=0, cache_write=0)

    def before(self, request):
        if Meter.spent >= self.max_usd:
            self.stopped = f"not finished: the US${self.max_usd:.2f} spending limit was reached"
        elif self.calls >= MAX_CALLS:
            self.stopped = f"stopped after {MAX_CALLS} calls to Claude"
        if self.stopped:
            raise RuntimeError(self.stopped)
        self.calls += 1

    def after(self, response):
        response.read()
        if response.status_code != 200:
            return
        u = response.json()["usage"]
        got = dict(input=u["input_tokens"], output=u["output_tokens"], cache_read=u.get("cache_read_input_tokens") or 0,
                   cache_write=u.get("cache_creation_input_tokens") or 0)
        rate = 5 if got["input"] + got["cache_read"] + got["cache_write"] > LONG_PROMPT else 1
        cost = rate * sum(n * p for n, p in zip(got.values(), PRICES[DEFAULT_MODEL])) / 1e6
        for k, v in got.items():
            self.tokens[k] += v
        self.cost += cost
        with Meter.lock:
            Meter.spent += cost


def prepare(source):
    """Write OSFI's page 40.08 rows to a CSV, with every column and label as OSFI published them."""
    INPUT.parent.mkdir(exist_ok=True)
    part = INPUT.with_suffix(".part")
    con = duckdb.connect()
    con.execute("CREATE TABLE page AS SELECT * FROM read_csv(?, header=true, all_varchar=true, delim=',', quote='\"') "
                "WHERE starts_with(COLUMNS('^Data Point Address/.*'), 'P4008')", [str(source)])
    n = con.execute("SELECT count(*) FROM page").fetchone()[0]
    if DB_PATH.exists():
        with duckdb.connect(str(DB_PATH), read_only=True) as db:
            want = db.execute("SELECT (SELECT count(*) FROM company_investments) + (SELECT count(*) FROM industry_totals)").fetchone()[0]
        if n != want:
            sys.exit(f"Not written: found {n:,} rows, but this project's database has {want:,}.")
    con.execute(f"COPY page TO '{part.as_posix()}' (HEADER, DELIMITER ',')")
    part.replace(INPUT)
    print(f"Wrote {n:,} rows to {INPUT}")


def ask_original(question, temp_path, key, max_usd, transport=None):
    """One question, with a fresh agent, as the original's page does. Returns a record without the grade."""
    meter = Meter(max_usd)
    http = httpx2.Client(event_hooks={"request": [meter.before], "response": [meter.after]}, transport=transport, timeout=600)
    client = anthropic.Anthropic(api_key=key, http_client=http)
    tools, agent = build_agent(temp_path, client)
    start, text, problem, calls = time.time(), "", None, []
    try:
        response = agent.run(question)
        text = str(response.content or "")
        calls = [dict(tool=t.tool_name, args=t.tool_args) for t in response.tools or []]
        if str(getattr(response.status, "value", response.status)).upper() != "COMPLETED":
            problem, text = f"error: {text[:300]}", ""
    except anthropic.AuthenticationError:
        raise
    except Exception as e:
        problem = f"error: {str(e)[:300]}"
    finally:
        tools.connection.close()
        http.close()
    return dict(model=DEFAULT_MODEL, app="original", problem=meter.stopped or problem, seconds=time.time() - start, cost_usd=meter.cost,
                tokens=meter.tokens, calls_to_claude=meter.calls, answer=text, tools=calls)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prepare", metavar="CSV", help="make the original's input file from OSFI's full PC2 download, then stop")
    ap.add_argument("--only", type=int, nargs="+", metavar="N", help="run only these question numbers")
    ap.add_argument("--max-usd", type=float, default=1.0, help="stop once this much has been spent (default 1.00)")
    ap.add_argument("--new", action="store_true", help="use new_questions.json")
    a = ap.parse_args()
    if a.prepare:
        return prepare(a.prepare)
    if not INPUT.exists():
        sys.exit("Not run: use --prepare first. See the top of this script.")
    questions = [q for q in json.loads((HERE / ("new_questions.json" if a.new else "questions.json")).read_text("utf-8")) if not a.only or q["id"] in a.only]
    if a.only and len(questions) != len(set(a.only)):
        sys.exit("Not run: --only takes question numbers from the list.")
    waiting = [q["id"] for q in questions if not q["verified"]]
    if waiting:
        sys.exit(f"Not run: these answers haven't been verified yet: {waiting}")
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key and sys.stdin.isatty():
        key = getpass.getpass("Paste your Anthropic API key (it stays hidden and isn't saved), then press Enter: ").strip()
    if not key:
        sys.exit("Not run: no API key was given.")
    try:
        next(iter(anthropic.Anthropic(api_key=key).models.list(limit=1)))   # free, and catches a bad key before any question
    except anthropic.AuthenticationError:
        sys.exit("Anthropic rejected the API key.")
    records = run_all(questions, key, a.max_usd)
    out = HERE / "results" / f"{datetime.now():%Y%m%d_%H%M%S}_original.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(records, indent=2, ensure_ascii=False, default=str), "utf-8")
    n = len(records)
    print(f"\nOriginal app on {DEFAULT_MODEL}: {sum(r['passed'] for r in records)}/{n} correct, "
          f"US${sum(r['cost_usd'] for r in records):.4f}, {sum(r['seconds'] for r in records) / n:.1f} s average")
    for r in records:
        if not r["passed"]:
            print(f"   Q{r['id']}: {r['reason']}")
    print(f"Full answers saved to {out}. Read them as well: the grading is automatic and can be wrong.")


def run_all(questions, key, max_usd, transport=None):
    logging.disable(logging.CRITICAL)   # Agno prints every query; they are saved with the answers instead
    home = os.getcwd()
    # The original's tools can write files, so it runs in a temporary folder that is removed afterwards.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as work:
        os.chdir(work)
        try:
            temp_path = preprocess_and_save(INPUT)

            def one(q):
                r = ask_original(q["question"], temp_path, key, max_usd, transport)
                # The original gets page 40.08 only, so for it investment income is still not in the data
                ok, why = grade([] if q["id"] in (15, 34) else q["expected"], SimpleNamespace(text=r["answer"], problem=r["problem"]))
                if r["problem"]:
                    ok, why = False, r["problem"]
                print(f"   Q{q['id']} done in {r['seconds']:.0f} s", flush=True)
                return dict(id=q["id"], passed=ok, reason=why, **r)

            with ThreadPoolExecutor(WORKERS) as pool:
                return list(pool.map(one, questions))
        finally:
            os.chdir(home)


if __name__ == "__main__":
    main()
