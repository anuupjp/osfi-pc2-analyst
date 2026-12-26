"""Starting file for the public web version on Streamlit Community Cloud. On your own computer, run app.py instead.

It differs in two ways: it reads the prepared data in published/, and it never uses an API key set on the server, so visitors can't spend the owner's money.
"""
import importlib
import os
import runpy
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ["OSFI_PC2_WEB"] = "1"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
# A push updates the files while the server keeps running, with the old osfi_pc2 still in memory. Load it again when its files have changed.
version = max(f.stat().st_mtime_ns for f in (ROOT / "osfi_pc2").glob("*.py"))
with sys.__dict__.setdefault("osfi_pc2_lock", threading.Lock()):     # one visitor at a time, so nobody gets a half-loaded copy
    if getattr(sys, "osfi_pc2_version", None) != version:
        for name in [m for m in sys.modules if m.split(".")[0] == "osfi_pc2"]:
            sys.modules.pop(name, None)
        importlib.import_module("osfi_pc2.browse")
        importlib.import_module("osfi_pc2.examples")
        sys.osfi_pc2_version = version

runpy.run_path(str(ROOT / "app.py"), run_name="__main__")
