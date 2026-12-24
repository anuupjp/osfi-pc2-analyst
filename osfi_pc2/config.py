"""Settings shared by the loader, the app and the evaluation."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "pc2.duckdb"

ROW_CAP = 200          # most rows any query may return
QUERY_TIMEOUT_S = 20
MAX_TOOL_ROUNDS = 8

DEFAULT_MODEL = "claude-haiku-5-5"
# USD per million tokens: input, output, cache read, cache write (5 min).
# Source: platform.claude.com/docs pricing, read 2026-12-24.
PRICES = {
    "claude-haiku-5-5": (0.10, 0.50, 0.01, 0.125),
    "claude-sonnet-5-6": (2.00, 10.00, 0.10, 2.50),
    "claude-opus-5-6": (4.00, 20.00, 0.20, 5.00),
}
