"""Copy chosen answers from a test run into published/examples.json, word for word, for the app's ready-made answers.

    python evals/save_examples.py evals/results/20261226_123747.json

Read each answer by hand before adding it here. This refuses one that fails its check or states a figure no query returned.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from evals.grade import grade                             # noqa: E402
from osfi_pc2.config import EXAMPLES_PATH                 # noqa: E402
from osfi_pc2.examples import open_example                # noqa: E402
from osfi_pc2.figures import unsupported                  # noqa: E402
from osfi_pc2.query import connect                        # noqa: E402

# Question number and its short label, in the order shown
CHOSEN = {5: "Largest investors", 14: "Why the totals don't match", 48: "Highest net income", 34: "Intact or Aviva?", 62: "Industry combined ratio",
          57: "Three insurers ranked", 59: "Two yields compared", 60: "Is this yield fair?", 47: "Revenue growth in 2025", 33: "Corporate or provincial bonds",
          29: "Biggest foreign insurers", 44: "Something the data can't answer"}


def questions():
    return {q["id"]: q for f in sorted(HERE.glob("*questions.json")) for q in json.loads(f.read_text("utf-8"))}


def problem(con, example, expected):
    """Why an answer can't be used, or None."""
    a = open_example(con, example)
    if failed := [q.error for q in a.queries if q.error]:
        return f"a query failed: {failed[0]}"
    if bad := unsupported(a.text, a.queries, a.question):
        return f"no query returned {', '.join(bad)}"
    passed, reason = grade(expected, a)
    return None if passed else reason


def main():
    path = Path(sys.argv[1])
    day = path.stem[:8]
    answers, asked, out = {r["id"]: r for r in json.loads(path.read_text("utf-8"))}, questions(), []
    with connect() as con:
        for i, label in CHOSEN.items():
            r = answers[i]
            example = dict(id=i, label=label, question=asked[i]["question"], answer=r["answer"], sql=r["sql"], model=r["model"], date=f"{day[:4]}-{day[4:6]}-{day[6:]}")
            if why := problem(con, example, asked[i]["expected"]):
                sys.exit(f"Question {i} can't be used: {why}")
            out.append(example)
    EXAMPLES_PATH.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", "utf-8", newline="\n")
    print(f"Saved {len(out)} answers to {EXAMPLES_PATH}")


if __name__ == "__main__":
    main()
