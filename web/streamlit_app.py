"""Starting file for the public web version on Streamlit Community Cloud. On your own computer, run app.py instead.

It differs in two ways: it reads the prepared data in published/, and it never uses an API key set on the server, so visitors can't spend the owner's money.
"""
import os
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ["OSFI_PC2_WEB"] = "1"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
runpy.run_path(str(ROOT / "app.py"), run_name="__main__")
