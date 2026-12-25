#!/usr/bin/env python3
# Copyright © 2026 Qhero (https://qhero.net) · No warranty · Additional terms (GPL section 7): LEGAL.md
# SPDX-License-Identifier: GPL-3.0-or-later
"""The DirectX of the games, for real. GitHub Actions runs it (games.yml): it uses the home folder it finds.

    games_real.py levels DIR   every DirectX that Omninstall can choose draws a triangle, in 64 and 32 bits (directx.cpp)
    games_real.py cave DIR     Cave Story, of 2004 (DirectDraw), just as its author gives it
    games_real.py osu DIR      osu!, of today (DirectX 11)
    games_real.py taisei DIR   Taisei Project, of today (DirectX 12)

There is no graphics card there: the processor draws with Vulkan (lavapipe), so the card is made up here and the choice is Omninstall's.
"""
import glob
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

from windows_real import omninstall, sh

import core
import directx
import jail
import windows

ALL = {e for v in directx.DXVK for e in v[3]}
CARDS = {"none": None, "2012": {"name": "Old", "vulkan": (1, 2), "has": ALL}, "2020": {"name": "Middle", "vulkan": (1, 3), "has": {"VK_EXT_robustness2"}}, "today": {"name": "New", "vulkan": (1, 4), "has": ALL}}
GAMES = {"cave": ("https://studiopixel.jp/binaries/dou_1006.zip", "68d0dfab0afa2bfb0c6f750638d6a8883576cbbe33f65be8ff51d74272d0eea0", None, "ddraw.dll", ()),
         "osu": ("https://github.com/ppy/osu/releases/download/2026.1223.1-lazer/install.exe", "be6c3cc5c29b33fea2717f6ac3f07f0cc9a13a5be740d457543734cee29a57db", "directx", "d3d11.dll", ()),
         "taisei": ("https://github.com/taisei-project/taisei/releases/download/v1.4.6/Taisei-1.4.6-setup-x86_64.exe", "b0dce96b538f16ad6e351117a2682878af32ca1b9d8f5358e114f468b8a4daa9", "directx12", "d3d12core.dll",
                    ("--renderer", "sdlgpu", "--width", "1280", "--height", "720"))}


def the_app():
    return next(((k, v) for k, v in core.Registry.all().items() if v.get("prefix")), (None, None))


def improve(e, key, card):
    with mock.patch.object(directx, "graphics", return_value=card):
        job = core.Job(core.T("x", "x"), windows.component_steps(e, key))
        done = job.execute()
    print("\n".join(str(x) for x in list(job.lines)[-12:]), job.result, flush=True)
    return done


def draws(e, exe, level):
    """What the program wrote: «ok | the card | the colour»."""
    said = Path(e["prefix"]) / "drive_c/result.txt"
    said.unlink(missing_ok=True)
    env = {**os.environ, **windows.env_for(e["prefix"], e["wine"])}
    subprocess.run(["timeout", "120", *windows.sandbox(e["prefix"], [exe]), e["wine"], str(exe), str(level), r"C:\result.txt"], env=env, check=False)
    return said.read_text().strip() if said.exists() else "nothing ran"


def levels(d):
    bad = []
    for bits, cc in (("64", "x86_64"), ("32", "i686")):
        sh(f"{cc}-w64-mingw32-g++", "-O2", "-s", "-static", "-o", d / f"dx{bits}.exe", Path(__file__).with_name("directx.cpp"), "-luuid", "-lgdi32")
    omninstall("install", d / "dx64.exe")
    app_id, e = the_app()
    for name, card in CARDS.items():
        for key in ("directx", *(["directx12"] if name == "today" else [])):
            if not improve(e, key, card):
                bad.append(f"{name}: {key} was not added")
                continue
            for bits in ("64", "32"):
                for level in (9, 11, 12) if key == "directx12" else (9, 11):
                    got = draws(e, d / f"dx{bits}.exe", level)
                    good = re.fullmatch(r"ok \| .* \| 5[01] 153 255", got) and bool(re.search("llvmpipe|RX 6700", got)) == (name != "none")   # DXVK says the true name, or that AMD in Direct3D 9; Wine's own, an old NVIDIA
                    print("✓" if good else "✗", name, key, f"Direct3D {level}, {bits} bits:", got, flush=True)
                    if not good:
                        bad.append(f"{name}, Direct3D {level}, {bits} bits: {got}")
    jail.stop(e["prefix"], e["wine"])
    omninstall("remove", app_id, "--yes")
    return bad


def loaded(prefix):
    """The DirectX that the open programs of that Windows have in memory, and whether it is Wine's own."""
    res = {}
    for f in glob.glob("/proc/[0-9]*/maps"):
        try:
            text = Path(f).read_text()
        except OSError:
            continue
        for p in set(re.findall(r"(/\S.*/(?:ddraw|d3d\w+|dxgi|winevulkan|opengl32)\.dll)$", text, re.M)):
            if os.path.exists(p) and (str(prefix) in p or "/engines/" in p):
                with open(p, "rb") as h:
                    res[os.path.basename(p)] = "Wine" if b"Wine builtin DLL" in h.read(128) else "added"
    return res


def look(what, png):
    """Of a picture, its number of colours (%k) or the print of what is seen (%#: the file itself also has the time)."""
    return subprocess.run(["identify", "-format", what, str(png)], stdout=subprocess.PIPE, universal_newlines=True, check=False).stdout


def picture(to):
    subprocess.run(["import", "-window", "root", str(to)], check=False)
    n = look("%k", to)
    return int(n) if n.isdigit() else 0


def press(key):
    """There is no window manager there: the window of the game has to be given the keyboard."""
    for w in subprocess.run(["xdotool", "search", "--onlyvisible", "--name", "."], stdout=subprocess.PIPE, universal_newlines=True, check=False).stdout.split():
        print("window", w, subprocess.run(["xdotool", "getwindowname", w, "getwindowgeometry", w], stdout=subprocess.PIPE, universal_newlines=True, check=False).stdout.split("\n"), flush=True)
        subprocess.run(["xdotool", "windowfocus", "--sync", w, "keydown", key, "sleep", "0.3", "keyup", key], timeout=10, check=False)


def game(name):
    def play(d):
        url, digest, key, dll, args = GAMES[name]
        bad, ctx = [], core.Job(core.T("", ""), [])
        file = core.download(ctx, url, d / url.rsplit("/", 1)[1], digest)
        omninstall("install", file, "--yes", limit=900)
        app_id, e = the_app()
        if not e:
            return ["it is not among the apps"]
        print(json.dumps(e, indent=1, default=str))
        time.sleep(20)
        jail.stop(e["prefix"], e["wine"])   # it may have opened by itself
        if key and not improve(e, key, CARDS["today"]):
            return [f"{key} was not added"]
        logs = Path(e["prefix"]) / "drive_c/dxlog"
        logs.mkdir()
        core.launch([*e["launch"], *args], {**(e.get("env") or {}), "DXVK_LOG_PATH": r"C:\dxlog", "WINEDEBUG": "-all", "SDL_GPU_DRIVER": "direct3d12"})   # Taisei could also draw with Vulkan
        shots, best = [], 0
        for i in range(12):   # four minutes: without a graphics card it is slow
            time.sleep(20)
            shots.append(picture(d / f"{name}-{i:02}.png"))
            used = loaded(e["prefix"])
            print(time.strftime("%H:%M:%S"), "colours:", shots[-1], used, flush=True)
            best = max(best, shots[-1])
            if i == 5:
                press("z")
        for f in [*logs.glob("*"), *Path(e["prefix"]).glob("drive_c/users/*/AppData/Roaming/*/log*.txt")]:
            print("==", f.name, *f.read_text("utf-8", "replace").splitlines()[:60], sep="\n")
        if best < 8:   # the title of Cave Story has 14
            bad.append(f"it draws nothing ({best} colours)")
        if name in ("cave", "taisei") and look("%#", d / f"{name}-04.png") == look("%#", d / f"{name}-11.png"):
            bad.append("the game does not begin when a key is pressed")
        if used.get(dll) != ("added" if key else "Wine"):
            bad.append(f"{dll} is not the one: {used}")
        jail.stop(e["prefix"], e["wine"])
        omninstall("remove", app_id, "--yes")
        if os.path.exists(e["prefix"]):
            bad.append("something stays after removing it")
        return bad
    return play


if __name__ == "__main__":
    if not os.environ.get("CI"):
        sys.exit("It installs and removes programs for real: only where nobody keeps anything (GitHub Actions).")
    to = Path(sys.argv[2]).resolve()
    to.mkdir(parents=True, exist_ok=True)
    wrong = levels(to) if sys.argv[1] == "levels" else game(sys.argv[1])(to)
    sys.exit("\n".join(["", *("✗ " + b for b in wrong)]) if wrong else 0)
