"""Grade an answer against the expected values."""
import re

from osfi_pc2.figures import NUM, SCALE


def number_in_text(want, text):
    """True if the text states this number, allowing for its own rounding.

    Expected dollar values are in thousands, so a figure with a scale word ("82.65 billion")
    must equal the value times 1,000. A bare figure may be in thousands or in dollars.
    """
    want = abs(want)
    if want == 0 and re.search(r"\b(no|none|zero)\b", text, re.I):
        return True
    if want == 1 and re.search(r"\bone (canadian )?(insurer|company)\b", text, re.I):
        return True
    for m in NUM.finditer(text):
        raw = m[1].replace(",", "")
        scale = SCALE.get((m[2] or "").lower())
        step = (10 ** -len(raw.split(".")[1]) if "." in raw else 1) * (scale or 1)
        got = float(raw) * (scale or 1)
        for target in [want * 1000] if scale else [want, want * 1000]:
            slack = max(step / 2, 0.005 if not scale else 0)  # expected values are held to 2 decimals
            if abs(got - target) <= slack + 1e-6 and step <= max(target * 0.01, 1):
                return True
    return False


def grade(expected, answer):
    """Return (passed, reason)."""
    if answer.problem and expected:
        return False, answer.problem
    if not expected:
        said_no = re.search(r"\b(not|isn't|doesn't|don't|no|cannot|can't|unable|outside|only)\b", answer.text, re.I)
        amounts = re.search(r"\$\s?\d", answer.text)
        return bool(said_no and not amounts), "should decline without giving a figure"
    text = re.sub(r"\bQ([1-4])\s*(?:-|of)?\s*(20\d\d)\b", r"Q\1 \2", answer.text)   # OSFI writes "Q4 - 2025"
    pos = -1
    for want in expected:
        if isinstance(want, str):
            pos = text.lower().find(want.lower(), pos + 1)
            if pos < 0:
                return False, f"missing or out of order: {want}"
        elif not number_in_text(want, answer.text):
            return False, f"missing number: {want:,.2f}"
    return True, "ok"
