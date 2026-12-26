"""Run the verified questions on each model and compare accuracy, cost and speed.

    python evals/compare_models.py                     Haiku 5.5 only
    python evals/compare_models.py --all               Haiku 5.5, Sonnet 5.6 and Opus 5.6
    python evals/compare_models.py --all --only 14     one question on all three
    python evals/compare_models.py --new               the ten later investment questions
    python evals/compare_models.py --balance           the ten balance sheet questions
    python evals/compare_models.py --income            the ten income statement questions
    python evals/compare_models.py --ratios            the ten ratio questions
    python evals/compare_models.py --everything        all five lists, one after the other

Uses ANTHROPIC_API_KEY if it is set, otherwise asks for a key. Calls are billed to that account.
"""
import argparse
import getpass
import json
import os
import sys
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE)]

import anthropic  # noqa: E402
from grade import grade  # noqa: E402

from osfi_pc2.agent import ask  # noqa: E402
from osfi_pc2.config import DEFAULT_MODEL, PRICES  # noqa: E402
from osfi_pc2.query import connect  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--all", action="store_true", help="compare all three models")
    ap.add_argument("--only", type=int, nargs="+", metavar="N", help="run only these question numbers")
    ap.add_argument("--new", action="store_true", help="use new_questions.json")
    ap.add_argument("--balance", action="store_true", help="use balance_questions.json")
    ap.add_argument("--everything", action="store_true", help="use all five lists")
    ap.add_argument("--ratios", action="store_true", help="use ratio_questions.json")
    ap.add_argument("--income", action="store_true", help="use income_questions.json")
    ap.add_argument("--draft", action="store_true", help="also run questions whose expected answers aren't verified yet")
    a = ap.parse_args()
    lists = ["questions", "new_questions", "balance_questions", "income_questions", "ratio_questions"]
    picked = lists if a.everything else [n for n, on in zip(lists[1:], (a.new, a.balance, a.income, a.ratios)) if on] or lists[:1]
    questions = [q for n in picked for q in json.loads((HERE / f"{n}.json").read_text("utf-8"))]
    if a.only:
        questions = [q for q in questions if q["id"] in a.only]
        if len(questions) != len(set(a.only)):
            sys.exit("Not run: --only takes question numbers from the list.")
    waiting = [q["id"] for q in questions if not q["verified"]]
    if waiting and a.draft:
        print(f"Draft run. A person hasn't verified the expected answers to these yet: {waiting}")
    elif waiting:
        sys.exit(f"Not run: these answers haven't been verified yet: {waiting}")
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key and sys.stdin.isatty():
        key = getpass.getpass("Paste your Anthropic API key (it stays hidden and isn't saved), then press Enter: ").strip()
    if not key:
        sys.exit("Not run: no API key was given.")
    client, con = anthropic.Anthropic(api_key=key), connect()
    records = []
    for model in PRICES if a.all else [DEFAULT_MODEL]:
        mine = []
        for q in questions:
            try:
                ans = ask(client, con, q["question"], model)
            except anthropic.AuthenticationError:
                sys.exit("Anthropic rejected the API key.")
            except anthropic.APIError as e:
                mine.append(dict(model=model, id=q["id"], passed=False, reason=f"API error: {e}", seconds=0, cost_usd=0))
                continue
            ok, why = grade(q["expected"], ans)
            mine.append(dict(model=model, id=q["id"], passed=ok, reason=why, seconds=ans.seconds, cost_usd=ans.cost_usd,
                             tokens=ans.tokens, unsupported=ans.unsupported, answer=ans.text, sql=[r.sql for r in ans.queries]))
        records += mine
        print(f"{model}: {sum(r['passed'] for r in mine)}/{len(mine)} correct, US${sum(r['cost_usd'] for r in mine):.4f}, "
              f"{sum(r['seconds'] for r in mine) / len(mine):.1f} s average, {sum(bool(r.get('unsupported')) for r in mine)} answers with figures no query returned")
        for r in mine:
            if r.get("unsupported"):
                print(f"   Q{r['id']}: not from a query: {', '.join(r['unsupported'])}")
            if not r["passed"]:
                print(f"   Q{r['id']}: {r['reason']}")
    out = HERE / "results" / f"{datetime.now():%Y%m%d_%H%M%S}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(records, indent=2, ensure_ascii=False), "utf-8")
    print(f"Full answers saved to {out}. Read them as well: the grading is automatic and can be wrong.")


if __name__ == "__main__":
    main()
