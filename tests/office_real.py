#!/usr/bin/env python3
# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""Microsoft's own Office installed for real on a clean system (office.yml): Word opens, its sign-in asks for an account, and it is removed.

    office_real.py DIR     DIR keeps what the screen showed (*.png) and what Wine said (word.log)

It does not sign in: from there on it is between each person and Microsoft.
"""
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "tests")]
from windows_real import omninstall, wait
NOBODY = "nobody@example.com"


def out(*cmd):
    return subprocess.run([str(c) for c in cmd], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, check=False, timeout=120).stdout


def words(d, name=None):
    """[(text, x, y)] of what the screen shows; name: it is kept."""
    shot, big = d / f"{name or 'now'}.png", d / "big.png"
    out("import", "-window", "root", shot)
    out("convert", shot, "-colorspace", "Gray", "-resize", "200%", big)
    rows = [r.split("\t") for r in out("tesseract", big, "-", "--psm", "11", "tsv").splitlines()]
    big.unlink(missing_ok=True)
    res = [(r[11], (int(r[6]) + int(r[8]) // 2) // 2, (int(r[7]) + int(r[9]) // 2) // 2) for r in rows if len(r) > 11 and r[11].strip() and r[0].isdigit()]
    if name:
        print(f"[{name}]", " ".join(x[0] for x in res)[:900], flush=True)
    return res


def writes(d, page):
    """Somebody clicks on the field, writes an account and presses «Next»: it is seen there, and Microsoft answers."""
    at = {t.lower(): (x, y) for t, x, y in page}
    x, y = at["instead"]   # «Enter a product key instead»: the field is above it, and «Next» (white letters: not read) below, at its right
    for i, where in enumerate(((x - 60, y - 45), (x + 60, y - 45))):
        out("xdotool", "mousemove", *where, "click", "1")
        time.sleep(2)
        print(where, out("xdotool", "getwindowfocus", "getwindowname", "getwindowgeometry").split(), flush=True)
        out("xdotool", "type", "--delay", "80", NOBODY)
        time.sleep(3)
        if any("nobody" in w[0].lower() for w in words(d, f"3-account-{i}")):
            break
    else:
        return ["what is written in the sign-in of Word is not seen"]
    out("xdotool", "mousemove", x + 165, y + 80, "click", "1")
    answer = lambda: [w[0] for w in words(d, "4-answer") if w[0].lower() not in at and "nobody" not in w[0].lower()]   # noqa: E731
    return [] if wait(lambda: len(answer()) > 3, 60, 6) else ["Microsoft does not answer to the account"]


def main(d):
    import core
    import jail
    d.mkdir(parents=True, exist_ok=True)
    omninstall("install", "office", "--route=office-wine", "--yes", limit=3600)
    app_id, e = next(((k, v) for k, v in core.Registry.all().items() if v.get("kind") == "office"), (None, None))
    if not e:
        return ["Office was not installed"]
    bad, said = [], lambda *what: any(w in x[0].lower() for x in words(d) for w in what)
    print([p["name"] for p in e["programs"]])
    word = next(p["launch"] for p in e["programs"] if "word" in p["name"].lower())
    env = {**os.environ, **e["env"], "WINEDEBUG": os.environ.get("OMN_DEBUG", "err+all,fixme+urlmon,fixme+mshtml,fixme+jscript,fixme+ieframe"), "WINEDEBUGGER": ""}
    with open(d / "word.log", "wb") as log:
        subprocess.Popen([*map(str, word)], env=env, stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True)
        if not wait(lambda: said("create"), 180, 5):
            bad.append("Word did not open, or did not offer to sign in")
        shown = words(d, "1-word")
        button = next(((x, y) for t, x, y in shown[::-1] if t == "Create"), None)   # «Create account»: «Sign in», with white letters, is at its left
        if button:
            out("xdotool", "mousemove", button[0] - 200, button[1], "click", "1")
            if not wait(lambda: said("instead", "temporary"), 120, 5) or said("temporary"):
                bad.append("Word does not let anybody sign in")
            else:
                bad += writes(d, words(d, "2-sign-in"))
        jail.stop(e["prefix"], e["wine"])
    (d / "now.png").unlink(missing_ok=True)
    omninstall("remove", app_id, "--yes")
    left = [p for p in (e["prefix"], *e["paths"]) if os.path.exists(p)]
    return bad + ([f"it stays after removing it: {left}"] if left else [])


if __name__ == "__main__":
    if not os.environ.get("CI"):
        sys.exit("It installs and removes programs for real: only where nobody keeps anything (GitHub Actions).")
    wrong = main(Path(sys.argv[1]).resolve())
    sys.exit("\n".join(["", *("✗ " + b for b in wrong)]) if wrong else 0)
