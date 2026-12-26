"""Counts the free questions on the web version, which the owner of the app pays for.

The count lives in the server's memory, so it starts again when the app restarts. The owner's monthly spend limit
at Anthropic is the real protection.
"""
import sys
import threading
from datetime import datetime, timezone

from .config import FREE_PER_DAY


def _today():
    return datetime.now(timezone.utc).date()


# Kept on sys, because a push loads this package again and the count must not start over then
_count = sys.__dict__.setdefault("osfi_pc2_free_questions", {"day": None, "used": 0, "lock": threading.Lock()})


def _new_day():
    if _count["day"] != _today():
        _count.update(day=_today(), used=0)


def left_today():
    with _count["lock"]:
        _new_day()
        return max(FREE_PER_DAY - _count["used"], 0)


def take_one():
    """Count one question before it is asked. False when today's are used up."""
    with _count["lock"]:
        _new_day()
        if _count["used"] >= FREE_PER_DAY:
            return False
        _count["used"] += 1
        return True
