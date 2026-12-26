"""Find dollar amounts and percentages in an answer that no query returned.

This catches figures the model worked out in its head. It can't tell whether a query
was the right one, so it adds to reading the SQL and doesn't replace it.

A gap in percentage points is fine without a query, if it is the difference between two percentages
in the same paragraph that queries did return.
"""
import re
from decimal import Decimal

SCALE = {"thousand": 1e3, "million": 1e6, "billion": 1e9, "k": 1e3, "m": 1e6, "b": 1e9, "bn": 1e9}
NUM = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*(thousand|million|billion|bn|k|m|b)?\b", re.I)


def _cells(queries):
    """Every number a query returned, with whether its column says it is in dollars."""
    for q in queries:
        if q.error is None:
            for row in q.rows:
                for name, v in zip(q.columns, row):
                    if isinstance(v, (int, float, Decimal)) and not isinstance(v, bool):
                        yield abs(float(v)), "dollar" in name.lower()
                    elif isinstance(v, str):     # a caution can state a percentage
                        for p in re.findall(r"(\d+(?:\.\d+)?)%", v):
                            yield float(p), False


def unsupported(text, queries, question=""):
    """Return the figures in the text, as written, that match nothing the queries returned."""
    cells = set(_cells(queries))
    asked = {m[0].strip().lower() for m in NUM.finditer(question)}
    missing, returned = [], []   # returned: the percentages a query gave, by paragraph
    for m in NUM.finditer(text):
        raw, word = m[1].rstrip(","), (m[2] or "").lower()
        dollar = text[:m.start()].rstrip().endswith("$")
        percent = re.match(r"\s*(%|percent|per cent)", text[m.end(1):], re.I)
        if len(word) in (1, 2) and not dollar:
            word = ""
        # Years, ids, counts and codes are not checked
        if not (dollar or percent or word or "," in raw) or m[0].strip().lower() in asked:
            continue
        number = float(raw.replace(",", ""))
        # "Below 100% is a profit" is the break-even line, not a figure from the data
        if percent and number == 100 and re.search(r"\b(above|below|over|under)\s+$", text[:m.start()], re.I):
            continue
        half = 0.5 * 10 ** -(len(raw.split(".")[1]) if "." in raw else 0) + 1e-9
        ok, paragraph = False, text.count("\n\n", 0, m.start())
        for v, in_dollars in cells:
            if percent:
                forms = (v, v * 100)
            elif word:
                # v in thousands, or already converted by the query to the unit written here
                forms = (v * 1000 / SCALE[word], v) + ((v / SCALE[word],) if in_dollars else ())
            elif dollar:
                forms = (v, v * 1000)
            else:
                # A bare number is often a table cell whose unit is in the column heading
                forms = (v, v * 1000, v / 1000, v / 1e6)
            if any(abs(number - f) <= half for f in forms):
                ok = True
                if not percent:
                    break
                returned += [(paragraph, f) for f in forms if abs(number - f) <= half]
        if not ok:
            shown = ("$" if dollar else "") + raw + (" " + word if word else "") + ("%" if percent else "")
            points = percent and re.match(r"[\s-]*percentage[\s-]+points?\b", text[m.end(1):], re.I)
            missing.append((shown, paragraph, number, half, points))
    out = []
    for shown, paragraph, number, half, points in missing:
        near = [f for where, f in returned if where == paragraph]
        if points and any(abs(abs(a - b) - number) <= half for a in near for b in near):
            continue
        if shown not in out:
            out.append(shown)
    return out
