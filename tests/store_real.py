#!/usr/bin/env python3
# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""The store against the real catalogues: what each system has, and apps of every source installed, brought up to date and removed. GitHub Actions runs it (store.yml).

    store_real.py lists   the four catalogues, and what a search finds
    store_real.py mac     Mac apps from their makers: the right file, with its fingerprint
    store_real.py SOURCE  snap, arch, rpm, web, deb, windows or android: installed, opened, updated from an older version (when Omninstall is the one that does it) and removed

It installs and removes programs for real: only where nobody keeps anything.
"""
import os
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT / "tests")]
from windows_real import omninstall

BAD = []


def check(ok, what):
    print("✓" if ok else "✗", what, flush=True)
    if not ok:
        BAD.append(what)
    return ok


def do(job):
    import core
    job.echo = True
    ok = job.execute()
    check(ok, core.tr(job.title) + ("" if ok else f": {job.error}"))
    return ok and job.result["app"]


def install(ref, name, route=None):
    """The way that the store offers first, or that one."""
    import core
    import store
    print(f"\n=== {ref}", flush=True)
    way = next(r for r in store.routes_for([ref], name) if route in (None, r.id))
    if not check(not way.why, f"{ref}: «{core.tr(way.title)}»" + (f": {core.tr(way.why)}" if way.why else "")):
        return None
    return do(core.Job(core.T(name, name), way.build({})))


def renew(app):
    """As if it had come months ago: it is on the list of what is new, it is updated alone and leaves the list."""
    import core
    import upkeep
    e = core.Registry.all()[app]
    check(bool(e.get("source")), f"{app}: the registry says where it came from: {e.get('source')}")
    core.Registry.put(app, **{**e, "version": "0.1", "source": {**e["source"], "mark": "0"}})
    seen = [x for x in upkeep.mine() if x["id"] == app]
    if not check(bool(seen), f"{app}: a newer version is seen: {seen}"):
        return
    do(upkeep.renew_job(app))
    now = core.Registry.all().get(app, {})
    check(now.get("version") == e.get("version") and now.get("source") == e["source"], f"{app}: {now.get('version')}, as before")
    check(not upkeep.mine(), "nothing newer is left")
    check(len(core.Registry.all()) == len({x.get("name") for x in core.Registry.all().values()}), "and it is not there twice")


def remove(app):
    import core
    omninstall("remove", app, "--yes")
    check(app not in core.Registry.all(), f"{app}: removed")


def out(*cmd):
    return subprocess.run([str(c) for c in cmd], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, check=False, timeout=300).stdout.strip()


def lists():
    import catalog
    for system, least, known in (("linux", 2500, "Firefox"), ("windows", 10000, "Google Chrome"), ("android", 3000, "NewPipe"), ("mac", 2500, "Google Chrome")):
        said = omninstall("catalog", system)
        total = int(said.rsplit(" apps ·", 1)[0].rsplit("\n", 1)[-1])
        check(total >= least and known in said, f"{system}: {total} apps, and {known} in the first page")
    for system in ("windows", "apple"):
        same = [(r[1], t[0]) for r in catalog.rows(system)[:300] for t in catalog.twins(system, r[0], r[1], r[4] if system == "apple" else "")]
        check(len(same) > 25, f"{system}: of the 300 most used, {len(same)} are also made for Linux: {same}")
    check(len(catalog.rows("appimage")) > 300, "AppImage")
    for words, there in (("telegram", "Telegram"), ("yazi", "arch"), ("rectangle", "cask"), ("notepad++", "Notepad++")):
        check(there in omninstall("search", words), f"«{words}» finds {there}")


def mac():
    import core
    import inspector
    import store
    got = []
    store.inspect_steps = lambda ctx, f, make, trusted: got.append((inspector.inspect(str(f)), trusted["level"])) or f.unlink()
    for token in ("rectangle", "iina", "the-unarchiver", "appcleaner", "keka"):
        job = core.Job(core.T(token, token), store.cask_steps(token, token, "macvm"))
        job.echo = True
        ok = job.execute()
        check(ok and got[-1][0]["family"] == "apple", f"{token}: " + (f"{got[-1][0]['kind']}, {got[-1][1]}" if ok else str(job.error)))


def snap():
    app = install("snap:hello-world", "Hello World")
    if app:
        check("Hello World" in out("/snap/bin/hello-world"), "it runs")
        mine = Path.home() / "snap/hello-world/common/mine.txt"
        mine.parent.mkdir(parents=True, exist_ok=True)
        mine.write_text("mine")
        remove(app)
        there = Path.home() / ".local/share/Trash/files/hello-world/common/mine.txt"
        check(there.is_file() and there.read_text() == "mine" and not mine.exists(), "what it kept is in the Trash, not lost")
        check("hello-world" not in out("snap", "list"), "and Snap no longer has it")


def arch():
    app = install("arch:yazi", "Yazi")
    if app:
        menu = list((Path.home() / ".local/share/applications").glob("*yazi*"))
        check(bool(menu) and "distrobox" in menu[0].read_text(), f"it is in the menu: {menu}")
        check("Yazi" in out("distrobox", "enter", "omninstall-arch", "--", "yazi", "--version"), "it runs")
        import core
        import upkeep
        do_box = [s for s in upkeep.update_steps() if s.argv and s.argv[0] == "distrobox"]
        job = core.Job(core.T("x", "Update the container"), do_box)
        job.echo = True
        check(bool(do_box) and job.execute(), "its container is updated with everything")
        remove(app)
        check(not any(m.exists() for m in menu) and "omninstall-arch" not in out("podman", "ps", "-a"), "its icon and its container go with it")


def rpm():
    """A file of Fedora on an Ubuntu: in a container of its own distribution."""
    f = Path(tempfile.mkdtemp()) / "fastfetch.rpm"
    urllib.request.urlretrieve("https://github.com/fastfetch-cli/fastfetch/releases/latest/download/fastfetch-linux-amd64.rpm", f)
    omninstall("install", f, "--route=box", "--yes", limit=1500)
    import core
    app = next((i for i, e in core.Registry.all().items() if e.get("box") == "omninstall-fedora"), None)
    if check(bool(app), f"it is in «My apps»: {app}"):
        check("fastfetch" in out("distrobox", "enter", "omninstall-fedora", "--", "fastfetch", "--version"), "it runs")
        check((Path.home() / ".local/bin/fastfetch").exists(), "and it is in the terminal like any other")
        remove(app)
        check("omninstall-fedora" not in out("podman", "ps", "-a"), "its container goes with the last app")


def web():
    app = install("web:photopea", "Photopea")
    if app:
        entry = Path.home() / f".local/share/applications/omninstall-{app}.desktop"
        check(entry.exists() and not out("desktop-file-validate", entry), f"its icon in the menu: {entry}")
        remove(app)
        check(not entry.exists(), "and it goes with it")


def deb():
    """From the page of an old version to the one of today, with the way that the registry keeps."""
    import core
    app = install("github:sharkdp/hyperfine", "hyperfine")
    if not app:
        return
    new = out("dpkg-query", "-Wf", "${Version}", "hyperfine")
    check(bool(new), f"dpkg has it: {new}")
    source = core.Registry.all()[app]["source"]
    page = "https://github.com/sharkdp/hyperfine/releases/tag/v1.18.0"
    check("newer version" in omninstall("install", page, "--route=asset0", "--yes", ok=None), "an older file does not replace it by surprise")
    remove(app)
    omninstall("install", page, "--yes", limit=600)
    old = out("dpkg-query", "-Wf", "${Version}", "hyperfine")
    check(old == "1.18.0" and not core.Registry.all()[app].get("source"), f"the version that was asked for by its link stays as it is: {old}")
    core.Registry.put(app, **{**core.Registry.all()[app], "source": {**source, "mark": "v1.18.0"}})
    omninstall("update", limit=1500)
    check(out("dpkg-query", "-Wf", "${Version}", "hyperfine") == new, f"«omninstall update» brings it to {new}")
    remove(app)
    check("installed" not in out("dpkg-query", "-Wf", "${Status}", "hyperfine").split(), "and dpkg no longer has it")


def windows():
    import core
    app = install("winget:Notepad++.Notepad++", "Notepad++")
    if not app:
        return
    box = Path(core.Registry.all()[app]["prefix"])
    exe = next(box.rglob("notepad++.exe"), None)
    mine = next((box / "drive_c/users").iterdir()) / "mine.txt"
    mine.write_text("hello")
    subprocess.run(["pkill", "-f", "notepad[+][+]"], check=False)
    renew(app)
    check(exe and exe.exists() and mine.exists() and core.Registry.all()[app]["prefix"] == str(box), "in the same place, with your files")
    remove(app)
    check(not box.exists(), "nothing of it stays")


def android():
    app = install("fdroid:org.billthefarmer.notes", "Notes", "starter")
    if app:
        renew(app)
        remove(app)


if __name__ == "__main__":
    if not os.environ.get("CI"):
        sys.exit("It installs and removes programs for real: only where nobody keeps anything (GitHub Actions).")
    bin_ = Path(tempfile.mkdtemp())   # nobody is there to type a password in the window
    (bin_ / "pkexec").write_text('#!/bin/sh\nexec sudo -n "$@"\n')
    (bin_ / "pkexec").chmod(0o755)
    os.environ["PATH"] = f"{bin_}:{os.environ['PATH']}"
    {f.__name__: f for f in (lists, mac, snap, arch, rpm, web, deb, windows, android)}[sys.argv[1]]()
    sys.exit("\n".join(["", *("✗ " + b for b in BAD)]) if BAD else 0)
