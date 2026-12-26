"""Ready-made answers: real ones from a test run, kept word for word so anyone can read them without an API key.

Only the wording is stored. The SQL runs again on the data each time, so the tables under an answer are live.
evals/save_examples.py writes the file.
"""
import json

from .agent import Answer
from .config import EXAMPLES_PATH
from .query import QueryError, Result, run


def load_examples():
    """The saved answers by short label, in the order to show them."""
    return {e["label"]: e for e in json.loads(EXAMPLES_PATH.read_text("utf-8"))} if EXAMPLES_PATH.exists() else {}


def open_example(con, example) -> Answer:
    answer = Answer(example["question"], example["model"], example["answer"], saved=example["date"])
    for sql in example["sql"]:
        try:
            answer.queries.append(run(con, sql))
        except QueryError as e:
            answer.queries.append(Result(sql, error=str(e)))
    return answer
