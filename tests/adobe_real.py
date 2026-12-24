#!/usr/bin/env python3
# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""Adobe's official installer opened for real by Omninstall, up to its «Sign in» (from there on, it takes somebody's account). GitHub Actions runs it (adobe.yml).

    adobe_real.py DIR   installs the way of Adobe, looks at what its box can touch, puts a stand-in where Photoshop goes and removes it all.
                        DIR receives what the screen showed.
"""
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "tests")]
from windows_real import omninstall, wait


def out(*cmd):
    return subprocess.run([str(c) for c in cmd], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, check=False, timeout=120).stdout


def main(d):
    import adobe
    import core
    d.mkdir(parents=True, exist_ok=True)
    bad, apps = [], core.HOME / ".local/share/applications"

    def look(name):
        subprocess.run(["import", "-window", "root", str(d / f"{name}.png")], check=False)
        out("convert", d / f"{name}.png", "-colorspace", "Gray", "-resize", "200%", "/tmp/big.png")
        return out("tesseract", "/tmp/big.png", "-", "--psm", "11") + out("xwininfo", "-root", "-tree")   # 11: words anywhere, not a page of a book; and the titles of the windows

    def shows(name, text, seconds):
        ok = wait(lambda: text.lower() in look(name).lower(), seconds, 5)
        print("✓" if ok else "✗", name, "→", text, flush=True)
        if not ok:
            print(look(name))
            bad.append(f"{name}: «{text}» is not on the screen")
        return ok

    omninstall("install", "adobe", "--route=adobe", limit=2400)
    shows("1-adobe", "Sign in", 300)

    print(out("flatpak", "info", "--user", "--show-permissions", adobe.ID))
    (core.HOME / "private.txt").write_text("mine")
    inside = out("flatpak", "run", "--user", "--command=sh", adobe.ID, "-c",
                 'cat ~/private.txt; for x in ~/.bashrc ~/.config/autostart/x.desktop ~/.local/share/applications/x.desktop ~/Downloads/x.txt; do mkdir -p "$(dirname "$x")"; echo x >> "$x"; done; flatpak-spawn --host touch ~/ran')
    print(inside)
    if "mine" in inside or (core.HOME / "ran").exists() or (apps / "x.desktop").exists() or (core.HOME / ".config/autostart/x.desktop").exists():
        bad.append("its box can read or change what is yours")
    if not (core.HOME / "Downloads/x.txt").exists():
        bad.append("it cannot save in Downloads")

    # what Creative Cloud does when it installs Photoshop: its program appears in Program Files/Adobe
    there = adobe.PREFIX / "drive_c/Program Files/Adobe/Adobe Photoshop 2026/Photoshop.exe"
    there.parent.mkdir(parents=True, exist_ok=True)
    print(out("flatpak", "run", "--user", "--command=cp", adobe.ID, "-L", adobe.PREFIX / "drive_c/windows/system32/notepad.exe", there))   # from inside: it is a link to its Wine
    entry = apps / "omninstall-adobe.photoshop.desktop"
    if not wait(entry.exists, 90):
        bad.append(f"Photoshop did not appear in the menu: {sorted(p.name for p in apps.iterdir())}")
        entry = None
    if entry:
        print(entry.read_text())
        print(out("desktop-file-validate", entry), out("gio", "mime", "image/vnd.adobe.photoshop"))
        for n, where in enumerate((Path("/var/tmp/outside.psd"), core.HOME / "Pictures/inside.psd")):
            where.parent.mkdir(parents=True, exist_ok=True)
            where.write_text(f"document number {n}")
            subprocess.Popen(["gio", "launch", str(entry), str(where)])
            shows(f"2-{where.stem}", f"{where.name} - ", 90)   # the title Notepad gives to a file it could read
            print(out("xdotool", "search", "--name", "^outside.psd - ", "windowminimize"))
            time.sleep(3)
        if "outside.psd - " not in look("2-both"):
            bad.append("opening another document closed the program that was open")
    for f in adobe.PREFIX.parent.glob("logs/*"):
        print("---", f.name, "\n".join([x for x in f.read_text(errors="replace").splitlines() if "fixme" not in x][-8:]))

    omninstall("remove", adobe.APP, "--yes")
    time.sleep(5)
    left = [p for p in [adobe.BOX, core.HOME / ".local/share/flatpak/overrides" / adobe.ID, *apps.glob("*adobe*"), *(core.HOME / ".local/share/mime").glob("packages/*adobe*"), *core.ICONS.glob("*adobe*")] if p.exists()]
    if left or adobe.there() or adobe.APP in core.Registry.all():
        bad.append(f"something stays after removing it: {left} {list(core.Registry.all())}")
    look("3-after")
    return bad


if __name__ == "__main__":
    if not os.environ.get("CI"):
        sys.exit("It installs and removes programs for real: only where nobody keeps anything (GitHub Actions).")
    wrong = main(Path(sys.argv[1]).resolve())
    sys.exit("\n".join(["", *("✗ " + b for b in wrong)]) if wrong else 0)
