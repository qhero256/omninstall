# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""The whole catalogue of each system, from its official source: Flathub (Linux), winget (Windows), F-Droid (Android) and Homebrew (Mac).

Each one is downloaded once a week and digest.py makes it small in a process of its own. A Windows or Mac app that also exists for
Linux is found here (twin): that version comes first, because it is the one that works without tricks.
"""
import io
import json
import os
import re
import sqlite3
import subprocess
import sys
import threading
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from core import CACHE, OmninstallError, fetch, norm
from formats import zip_read
from system import ARCH

WEEK = 7 * 86400
FORM = 1   # raise it when the lists that digest.py writes change
WINGET_DB = CACHE / "winget.db"
LOCKS, LOCK = {}, threading.Lock()   # two windows at once: one downloads, the other waits
KEPT = {}   # list -> (date of its file, its rows)


def weekly(path, make):
    """The file, made again after a week. Without a connection the one from before serves, and it is tried again in an hour."""
    with LOCK:
        lock = LOCKS.setdefault(str(path), threading.Lock())
    with lock:
        if path.exists() and time.time() - path.stat().st_mtime <= WEEK:
            return path
        tmp = path.with_suffix(f".{os.getpid()}")   # the app and the command line may do it at the same time
        try:
            CACHE.mkdir(parents=True, exist_ok=True)
            tmp.write_bytes(make())
            tmp.replace(path)
        except (OmninstallError, OSError, KeyError, ValueError, zipfile.BadZipFile, subprocess.SubprocessError):
            if not path.exists():
                raise
            os.utime(path, (time.time(), time.time() - WEEK + 3600))
        finally:
            tmp.unlink(missing_ok=True)
    return path


def winget_file():
    """Microsoft's index of Windows apps (4 MB)."""
    def make():
        with zipfile.ZipFile(io.BytesIO(fetch("https://cdn.winget.microsoft.com/cache/source2.msix", timeout=30, limit=80_000_000))) as z:
            return zip_read(z, "Public/index.db", 200_000_000)
    return weekly(WINGET_DB, make)


def winget_db():
    return sqlite3.connect(f"file:{winget_file()}?mode=ro", uri=True, check_same_thread=False)


def flathub():
    page = lambda n: fetch(f"https://flathub.org/api/v2/collection/popular?page={n}&per_page=1000", timeout=40)
    head = page(1)
    with ThreadPoolExecutor(3) as ex:
        return b"[" + b",".join([head, *ex.map(page, range(2, min(json.loads(head)["totalPages"], 20) + 1))]) + b"]"


def homebrew():
    used = json.loads(fetch("https://formulae.brew.sh/api/analytics/cask-install/30d.json", timeout=40))
    return json.dumps(used).encode() + b"\n" + fetch("https://formulae.brew.sh/api/cask.json", headers={"Accept-Encoding": "gzip"}, timeout=60)


RAW = {"linux": flathub, "windows": lambda: b"", "android": lambda: fetch("https://f-droid.org/repo/index-v1.jar", timeout=120), "apple": homebrew,
       "appimage": lambda: fetch("https://appimage.github.io/feed.json", timeout=40)}


def rows(what):
    """The list of that system, as digest.py leaves it."""
    def make():
        args = [str(winget_file())] if what == "windows" else []
        r = subprocess.run([sys.executable, "-I", "-B", str(Path(__file__).with_name("digest.py")), what, *args], input=RAW[what](), capture_output=True, timeout=180)
        if r.returncode or len(json.loads(r.stdout)) < 2:
            raise OmninstallError("Ese catálogo ha llegado en un formato que no se entiende.", "That catalogue came in a format that makes no sense.")
        return r.stdout
    f = weekly(CACHE / f"catalog-{what}-{FORM}.json", make)
    date = f.stat().st_mtime_ns
    old = KEPT.get(what)
    if not old or old[0] != date:
        old = KEPT[what] = (date, json.loads(f.read_bytes()))
        KEPT.pop("twins", None)
    return old[1]


# --------------------------------------------------------------------------- the same app, made for Linux
# Its name there -> its id in Flathub, when the names are not the same
ALIAS = {"VLC media player": "org.videolan.VLC", "Zoom Workplace": "us.zoom.Zoom", "Mozilla Firefox": "org.mozilla.firefox", "Mozilla Thunderbird": "org.mozilla.thunderbird",
         "Telegram Desktop": "org.telegram.desktop", "Telegram for macOS": "org.telegram.desktop", "Microsoft Visual Studio Code": "com.visualstudio.code", "GIMP": "org.gimp.GIMP",
         "PuTTY": "uk.org.greenend.chiark.sgtatham.putty", "DBeaver Community Edition": "io.dbeaver.DBeaverCommunity", "draw.io Desktop": "com.jgraph.drawio.desktop", "OBS": "com.obsproject.Studio",
         "Zen Browser": "app.zen_browser.zen", "Signal": "org.signal.Signal", "Bitwarden": "com.bitwarden.desktop", "Postman": "com.getpostman.Postman", "Steam": "com.valvesoftware.Steam",
         "Sublime Text": "com.sublimehq.SublimeText", "Android Studio": "com.google.AndroidStudio", "Tor Browser": "org.torproject.torbrowser-launcher",
         "Opera Stable": "com.opera.Opera", "GeoGebra Classic": "org.geogebra.GeoGebra", "IntelliJ IDEA Ultimate": "com.jetbrains.IntelliJ-IDEA-Ultimate", "1Password": "com.onepassword.OnePassword",
         "Element": "im.riot.Riot", "Krita": "org.kde.krita", "Joplin": "net.cozic.joplin_desktop"}
ALIAS = {norm(k): v for k, v in ALIAS.items()}
NOBODY = {"com", "org", "net", "io", "app", "dev", "www", "github", "gitlab", "https", "http", "html"}   # they say nothing of who made it


def kin(a, b):
    a, b = norm(a), norm(b)
    return min(len(a), len(b)) > 2 and not {a, b} & NOBODY and (a.startswith(b) or b.startswith(a))


def twin(name, makers):
    """The Flathub row of that same app, or None. The same name is not enough («Loop», «Fuse»…): its maker, or a long name, must also be in the id."""
    names, ids = KEPT.get("twins") or (None, None)
    if names is None:
        names, ids = {}, {}
        for r in rows("linux"):
            if ARCH in r[6]:
                ids[r[0]] = r
                names.setdefault(norm(r[1]), r)
        KEPT["twins"] = names, ids
    k = norm(name)
    if ALIAS.get(k) in ids:
        return ids[ALIAS[k]]
    r = names.get(k)
    home = r[0].split(".")[:-1] if r else []
    return r if any(kin(m, h) for m in makers for h in home) or len(k) > 4 and any(kin(k, h) for h in home) else None


def twins(kind, wid, name, site=""):
    """[row] of the same app made for Linux, or []: Flathub not answering is no reason to show nothing."""
    makers = [wid.split(".")[0]] if kind == "windows" else re.split(r"[/.]", re.sub(r"^https?://", "", site).lower())[:5]
    if time.time() < KEPT.get("down", 0):   # a page asks for 48: one failed download is enough
        return []
    try:
        r = twin(name, makers)
    except (OmninstallError, OSError, ValueError, KeyError, subprocess.SubprocessError):
        r, KEPT["down"] = None, time.time() + 300
    return [r] if r else []
