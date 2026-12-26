"""Settings shared by the loader, the app and the evaluation."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "pc2.duckdb"                 # what the loader builds on this computer
PUBLISHED_PATH = ROOT / "published" / "pc2.duckdb"     # a copy kept in the repository, so the app works without a download
EXAMPLES_PATH = ROOT / "published" / "examples.json"   # ready-made answers


def is_web():
    """True for the public web version, which web/streamlit_app.py starts."""
    return os.environ.get("OSFI_PC2_WEB") == "1"


def data_path():
    """The database to read: the one built on this computer if there is one, otherwise the published copy."""
    return DB_PATH if DB_PATH.exists() and not is_web() else PUBLISHED_PATH


ROW_CAP = 200          # most rows any query may return
QUERY_TIMEOUT_S = 20
MAX_TOOL_ROUNDS = 8

DEFAULT_MODEL = "claude-haiku-5-5"

# Free questions on the web version, asked with the owner's key. They are off unless the server has a DEMO_API_KEY secret.
FREE_PER_DAY = 25           # all visitors together
FREE_PER_VISIT = 3
FREE_MAX_LENGTH = 500       # characters in one question
# USD per million tokens: input, output, cache read, cache write (5 min).
# Source: platform.claude.com/docs pricing, read 2026-12-24.
PRICES = {
    "claude-haiku-5-5": (0.10, 0.50, 0.01, 0.125),
    "claude-sonnet-5-6": (2.00, 10.00, 0.10, 2.50),
    "claude-opus-5-6": (4.00, 20.00, 0.20, 5.00),
}
