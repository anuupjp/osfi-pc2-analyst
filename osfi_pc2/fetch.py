"""Download OSFI's PC2 file from the Open Government portal, check it, and load it.

    python -m osfi_pc2.fetch                 download and load, if the data isn't loaded already
    python -m osfi_pc2.fetch --check         only say whether OSFI has published a newer file
    python -m osfi_pc2.fetch --download-only download without loading, to look at a newer file

The file is about 1.2 GB. An interrupted download carries on where it stopped. The CSV is deleted once it has loaded, unless you add --keep.
A newer file than the one this version was checked on is reported and not downloaded, because its new quarters need checking first.
"""
import argparse
import http.client
import json
import shutil
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import duckdb

from .config import DB_PATH
from .load import CHECKED_MD5, LoadError, _md5, load, need

RESOURCE = "1d3afc80-6482-4b27-93e9-91127825232f"
API = f"https://open.canada.ca/data/api/3/action/resource_show?id={RESOURCE}"
PAGE = "https://open.canada.ca/data/en/dataset/4c6c515f-7c44-4bb6-ab56-c5f79f75f705"
FOLDER = DB_PATH.parent / "download"
TRIES, CHUNK = 5, 1 << 20
NETWORK_ERRORS = (urllib.error.URLError, http.client.HTTPException, TimeoutError, ConnectionError)


def latest(api=API):
    """What the portal says about the file: dict(url, size, md5, date)."""
    try:
        with urllib.request.urlopen(api, timeout=60) as r:
            info = json.load(r)["result"]
        out = dict(url=info["url"], size=int(info["size"]), md5=info["hash"].lower(), date=info["last_modified"][:10])
    except NETWORK_ERRORS as e:
        raise LoadError(f"Couldn't reach the Open Government portal: {e}") from e
    except (KeyError, TypeError, ValueError, AttributeError) as e:
        raise LoadError(f"The portal's answer wasn't in the expected form. Download the file by hand from {PAGE}") from e
    need(len(out["md5"]) == 32, f"The portal gave no usable checksum. Download the file by hand from {PAGE}")
    return out


def loaded_md5(db_path=DB_PATH):
    """Checksum of the file the database was built from. None if there is no database, or it is from an older version of the app."""
    if not Path(db_path).exists():
        return None
    try:
        with duckdb.connect(str(db_path), read_only=True) as con:
            return con.execute("SELECT source_md5 FROM load_info").fetchone()[0]
    except duckdb.Error:
        return None


def download(info, folder=FOLDER, say=print, wait=3):
    """Download to folder and return the path. Carries on from an earlier part file, and raises LoadError unless size and checksum match."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    final = folder / "property_and_casualty_companies_quarterly_pc2.csv"
    part = folder / f"{info['md5']}.part"      # named after the file's checksum, so parts of two versions are never joined
    if final.exists() and final.stat().st_size == info["size"] and _md5(final) == info["md5"]:
        return final
    have = part.stat().st_size if part.exists() else 0
    free = shutil.disk_usage(folder).free
    need(free > info["size"] - have + 500_000_000, f"Not enough disk space: {free / 1e9:.1f} GB free, and the download needs {(info['size'] - have) / 1e9:.1f} GB.")
    for attempt in range(1, TRIES + 1):
        try:
            _continue(info, part, say)
            break
        except NETWORK_ERRORS as e:
            need(attempt < TRIES, f"The download stopped {TRIES} times ({e}). Run the same command again to carry on where it stopped.")
            say(f"Connection lost ({e}). Trying again...")
            time.sleep(wait * attempt)
    if part.stat().st_size != info["size"] or _md5(part) != info["md5"]:
        part.unlink()
        raise LoadError("The downloaded file doesn't match the portal's size and checksum, so it was deleted. Try again.")
    part.replace(final)
    return final


def _continue(info, part, say):
    have = part.stat().st_size if part.exists() else 0
    if have >= info["size"]:
        return
    request = urllib.request.Request(info["url"], headers={"Range": f"bytes={have}-"} if have else {})
    with urllib.request.urlopen(request, timeout=60) as r:
        if have and r.status != 206:      # the server sent the whole file again
            have = 0
        shown = time.time()
        with part.open("ab" if have else "wb") as f:
            while block := r.read(CHUNK):
                f.write(block)
                have += len(block)
                if have > info["size"]:
                    return                # caught by the size check
                if time.time() - shown > 5:
                    shown = time.time()
                    say(f"  {have / 1e6:,.0f} of {info['size'] / 1e6:,.0f} MB ({100 * have / info['size']:.0f}%)")
    if have < info["size"]:
        raise ConnectionError(f"the server stopped at {have / 1e6:,.0f} MB")


def fetch(check=False, download_only=False, keep=False, force=False, say=print, info=None, folder=FOLDER, db_path=DB_PATH, checked=CHECKED_MD5, **load_options):
    """Run the whole job. Returns a closing line."""
    info = info or latest()
    say(f"Latest file on the portal: {info['date']}, {info['size'] / 1e6:,.0f} MB")
    have, new = loaded_md5(db_path), info["md5"] != checked
    if check:
        if new:
            return "OSFI has published a file that this version of the app hasn't been checked on."
        return "Your data is up to date." if have == info["md5"] else "This is the file the app was checked on, but it isn't what is loaded now. Run without --check to load it."
    if new and not download_only:
        raise LoadError("OSFI has published a newer file, and this version of the app hasn't been checked on it. Nothing was downloaded and your data is unchanged. "
                        "Look for an update to the app, or add --download-only to look at the file yourself.")
    if have == info["md5"] and not (force or download_only):
        return "Your data is up to date, so nothing was downloaded."
    path = download(info, folder, say)
    if download_only:
        return f"Downloaded and checked: {path}"
    say("Download checked. Loading...")
    done = load(path, db_path, force=True, **load_options)
    if keep:
        return f"{done}\nThe CSV is at {path}"
    path.unlink()
    return done + "\nThe downloaded CSV was deleted, because the app doesn't need it any more."


def main():
    ap = argparse.ArgumentParser(description="Download OSFI's PC2 file and load it")
    ap.add_argument("--check", action="store_true", help="only say whether there is a newer file")
    ap.add_argument("--download-only", action="store_true", help="download without loading")
    ap.add_argument("--keep", action="store_true", help="keep the CSV after loading")
    ap.add_argument("--force", action="store_true", help="download and load even if the data is up to date")
    a = ap.parse_args()
    try:
        print(fetch(a.check, a.download_only, a.keep, a.force, say=lambda m: print(m, flush=True)))
    except LoadError as e:
        sys.exit(f"STOPPED: {e}")
    except OSError as e:
        sys.exit(f"STOPPED: {e}. If the app is open, close it and try again.")
    except KeyboardInterrupt:
        sys.exit("\nStopped. Run the same command again to carry on where it stopped.")


if __name__ == "__main__":
    main()
